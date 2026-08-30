<script lang="ts">
	// Batch-38d: the screen Batch-38c's GET /identities was built for —
	// an Admin reviewing *every* identity, not just the PENDING_VERIFICATION
	// queue /pending already covers. Scoped deliberately to what Batch-37's
	// real friction actually asked for: a DEACTIVATED (rejected) identity
	// can now be found and either put back (Reactivate, reusing the same
	// POST /activate endpoint /pending's Activate button already calls —
	// Identity.activate() has always allowed DEACTIVATED -> ACTIVE, this
	// page is only the missing GUI entry point) or removed for good
	// (Delete, Batch-37's endpoint). ACTIVE/LOCKED rows are shown for
	// visibility but have no actions here yet — Deactivate/Lock/Unlock
	// GUI is real future work (see MASTER_PROGRESS.md), not silently
	// skipped, just not what this batch was scoped to close.
	//
	// Batch-39d: the Roles column is no longer read-only. Each held role
	// gets a small revoke (×) control (POST /revoke-role, Batch-39b);
	// each row gets a dropdown of catalog roles it doesn't already hold
	// (GET /roles, Batch-39d's own new endpoint) plus an Assign button
	// (POST /assign-role). No "create role" UI — the catalog is
	// populated by self-registration's find-or-create (Batch-39c), same
	// as the backend; an Admin picks from what already exists.
	import { onMount } from 'svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { statusBadgeClass } from '$lib/status';
	import { roleBadgeClass } from '$lib/role';

	type AdminIdentity = {
		id: string;
		email: string;
		actor_type: string;
		status: string;
		roles: string[];
		created_at: string;
		display_name: string;
	};

	type CatalogRole = {
		id: string;
		name: string;
		description: string;
	};

	let identities = $state<AdminIdentity[] | null>(null);
	let catalogRoles = $state<CatalogRole[]>([]);
	let errorMessage = $state<string | null>(null);
	let forbidden = $state(false);
	// Same shared "which row is mid-request" pattern /pending uses — a
	// row can only ever be doing one action (Reactivate/Delete/Assign/
	// Revoke) at a time.
	let busyId = $state<string | null>(null);
	// Which catalog role is currently selected in each row's "Assign"
	// dropdown — keyed by identity id, since every row has its own
	// independent selection.
	let selectedRoleByIdentity = $state<Record<string, string>>({});

	// Session 3, Batch 16: which row (if any) has its display-name field
	// open for editing, plus that row's in-progress input value — same
	// "at most one thing happening at a time" shape `busyId` already
	// uses for row actions, kept separate since editing a name and
	// running a role/reactivate/delete action aren't mutually exclusive
	// states worth conflating.
	let editingNameId = $state<string | null>(null);
	let displayNameInput = $state('');

	async function loadIdentities() {
		errorMessage = null;
		forbidden = false;

		try {
			identities = await authedFetch<AdminIdentity[]>('/identities');
		} catch (error) {
			if (error instanceof ApiError && error.status === 403) {
				forbidden = true;
			} else if (error instanceof ApiError) {
				errorMessage = error.message;
			}
		}
	}

	async function loadCatalogRoles() {
		try {
			catalogRoles = await authedFetch<CatalogRole[]>('/roles');
		} catch (error) {
			// A 403 here is already reported by loadIdentities (same
			// require_admin gate) — no need to surface it twice. Any
			// other failure just leaves the Assign dropdown empty rather
			// than blocking the rest of the page.
			if (!(error instanceof ApiError && error.status === 403)) {
				errorMessage = error instanceof ApiError ? error.message : errorMessage;
			}
		}
	}

	onMount(() => {
		loadIdentities();
		loadCatalogRoles();
	});

	function updateRow(updated: AdminIdentity) {
		identities = (identities ?? []).map((row) => (row.id === updated.id ? updated : row));
	}

	function assignableRoles(identity: AdminIdentity): CatalogRole[] {
		return catalogRoles.filter((role) => !identity.roles.includes(role.name));
	}

	async function handleReactivate(id: string) {
		busyId = id;

		try {
			const updated = await authedFetch<AdminIdentity>(`/identities/${id}/activate`, {
				method: 'POST'
			});
			updateRow(updated);
		} catch (error) {
			errorMessage =
				error instanceof ApiError ? error.message : 'Could not reactivate this identity.';
		} finally {
			busyId = null;
		}
	}

	async function handleDelete(id: string, email: string) {
		if (
			!confirm(
				`Permanently delete ${email}? This frees their email for reuse and cannot be undone.`
			)
		) {
			return;
		}

		busyId = id;

		try {
			await authedFetch(`/identities/${id}`, { method: 'DELETE' });
			identities = (identities ?? []).filter((row) => row.id !== id);
		} catch (error) {
			errorMessage = error instanceof ApiError ? error.message : 'Could not delete this identity.';
		} finally {
			busyId = null;
		}
	}

	async function handleAssignRole(id: string) {
		const roleName = selectedRoleByIdentity[id];
		if (!roleName) return;

		busyId = id;

		try {
			const updated = await authedFetch<AdminIdentity>(`/identities/${id}/assign-role`, {
				method: 'POST',
				body: JSON.stringify({ role_name: roleName })
			});
			updateRow(updated);
			selectedRoleByIdentity = { ...selectedRoleByIdentity, [id]: '' };
		} catch (error) {
			errorMessage = error instanceof ApiError ? error.message : 'Could not assign that role.';
		} finally {
			busyId = null;
		}
	}

	function startEditingName(identity: AdminIdentity) {
		editingNameId = identity.id;
		displayNameInput = identity.display_name;
	}

	function cancelEditingName() {
		editingNameId = null;
	}

	async function handleSaveDisplayName(id: string) {
		busyId = id;

		try {
			const updated = await authedFetch<AdminIdentity>(`/identities/${id}/change-display-name`, {
				method: 'POST',
				body: JSON.stringify({ display_name: displayNameInput })
			});
			updateRow(updated);
			editingNameId = null;
		} catch (error) {
			errorMessage =
				error instanceof ApiError ? error.message : 'Could not change that display name.';
		} finally {
			busyId = null;
		}
	}

	async function handleRevokeRole(id: string, roleName: string) {
		busyId = id;

		try {
			const updated = await authedFetch<AdminIdentity>(`/identities/${id}/revoke-role`, {
				method: 'POST',
				body: JSON.stringify({ role_name: roleName })
			});
			updateRow(updated);
		} catch (error) {
			// A 409 here means "this identity's only role" — surfaced as
			// an in-page message rather than silently doing nothing,
			// since Identity.revoke_role() itself is what refuses it
			// (an Identity must always hold at least one role).
			errorMessage = error instanceof ApiError ? error.message : 'Could not revoke that role.';
		} finally {
			busyId = null;
		}
	}
</script>

<div class="card stack">
	<h1>Admin dashboard</h1>

	{#if forbidden}
		<p class="alert alert-error" role="alert">
			You don't have permission to view this page. Admin access required.
		</p>
	{:else if errorMessage}
		<p class="alert alert-error" role="alert">{errorMessage}</p>
	{:else if identities === null}
		<p>Loading…</p>
	{:else if identities.length === 0}
		<p class="muted">No identities exist yet.</p>
	{:else}
		<!-- Batch-38d follow-up: this table has more columns (Email, Actor
		     type, Status, Roles, Registered, Actions) than /pending's, wide
		     enough to overflow the card's max-width and spill buttons
		     outside the card's visible border. `.table-scroll` keeps the
		     table itself the thing that scrolls horizontally when it's too
		     wide, so every cell — including the action buttons — stays
		     inside the card's boundary no matter the viewport width. -->
		<div class="table-scroll">
			<table class="table">
				<thead>
					<tr>
						<th>Display name</th>
						<th>Email</th>
						<th>Actor type</th>
						<th>Status</th>
						<th>Roles</th>
						<th>Registered</th>
						<th></th>
					</tr>
				</thead>
				<tbody>
					{#each identities as identity (identity.id)}
						<tr>
							<td>
								{#if editingNameId === identity.id}
									<span class="row">
										<input
											type="text"
											bind:value={displayNameInput}
											maxlength="100"
											disabled={busyId === identity.id}
										/>
										<button
											type="button"
											class="btn btn-sm"
											onclick={() => handleSaveDisplayName(identity.id)}
											disabled={busyId === identity.id || !displayNameInput}
										>
											{busyId === identity.id ? 'Working…' : 'Save'}
										</button>
										<button
											type="button"
											class="btn btn-secondary btn-sm"
											onclick={cancelEditingName}
											disabled={busyId === identity.id}
										>
											Cancel
										</button>
									</span>
								{:else}
									<span class="row">
										{identity.display_name}
										<button
											type="button"
											class="btn btn-secondary btn-sm"
											onclick={() => startEditingName(identity)}
										>
											Edit
										</button>
									</span>
								{/if}
							</td>
							<td>{identity.email}</td>
							<td>{identity.actor_type}</td>
							<td>
								<span class={statusBadgeClass(identity.status)}>{identity.status}</span>
							</td>
							<td>
								<div class="role-cell">
									{#each identity.roles as role (role)}
										<span class="role-chip">
											<span class={roleBadgeClass(role)}>{role}</span>
											<button
												type="button"
												class="role-chip__revoke"
												title={`Revoke ${role}`}
												aria-label={`Revoke ${role} from ${identity.email}`}
												onclick={() => handleRevokeRole(identity.id, role)}
												disabled={busyId === identity.id}
											>
												×
											</button>
										</span>
									{/each}

									{#if assignableRoles(identity).length > 0}
										<span class="role-assign">
											<select
												bind:value={selectedRoleByIdentity[identity.id]}
												disabled={busyId === identity.id}
											>
												<option value="">+ Assign role…</option>
												{#each assignableRoles(identity) as role (role.id)}
													<option value={role.name}>{role.name}</option>
												{/each}
											</select>
											<button
												type="button"
												class="btn btn-secondary btn-sm"
												onclick={() => handleAssignRole(identity.id)}
												disabled={busyId === identity.id || !selectedRoleByIdentity[identity.id]}
											>
												Assign
											</button>
										</span>
									{/if}
								</div>
							</td>
							<td>{new Date(identity.created_at).toLocaleString()}</td>
							<td class="row">
								{#if identity.status === 'DEACTIVATED'}
									<button
										class="btn btn-sm"
										onclick={() => handleReactivate(identity.id)}
										disabled={busyId === identity.id}
									>
										{busyId === identity.id ? 'Working…' : 'Reactivate'}
									</button>
									<button
										class="btn btn-danger btn-sm"
										onclick={() => handleDelete(identity.id, identity.email)}
										disabled={busyId === identity.id}
									>
										{busyId === identity.id ? 'Working…' : 'Delete'}
									</button>
								{:else if identity.status === 'PENDING_VERIFICATION'}
									<button
										class="btn btn-danger btn-sm"
										onclick={() => handleDelete(identity.id, identity.email)}
										disabled={busyId === identity.id}
									>
										{busyId === identity.id ? 'Working…' : 'Delete'}
									</button>
									<span class="muted" style="font-size: 0.8125rem;">Or use Pending approvals</span>
								{:else}
									<span class="muted" style="font-size: 0.8125rem;">No actions yet</span>
								{/if}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{/if}
</div>

<style>
	/* Batch-39d: the Roles cell now holds a chip per held role (badge +
	   revoke button) plus an assign control, stacked so a row with
	   several roles doesn't force the whole table wider — wraps onto
	   multiple lines within the cell instead. */
	.role-cell {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: var(--space-1);
	}

	.role-chip {
		display: inline-flex;
		align-items: center;
		gap: 2px;
	}

	/* A small, deliberately unobtrusive × next to each badge — reads as
	   "part of the badge," not its own separate button competing for
	   attention with Reactivate/Delete over in the Actions column. */
	.role-chip__revoke {
		border: none;
		background: transparent;
		color: var(--color-text-muted);
		font-size: 0.9rem;
		line-height: 1;
		cursor: pointer;
		padding: 0 2px;
	}

	.role-chip__revoke:hover:not(:disabled) {
		color: var(--color-danger);
	}

	.role-chip__revoke:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	.role-assign {
		display: inline-flex;
		align-items: center;
		gap: var(--space-1);
	}

	.role-assign select {
		font-size: 0.8125rem;
		padding: 0.15rem 0.4rem;
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-surface);
		color: var(--color-text);
	}
</style>
