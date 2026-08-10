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
	};

	let identities = $state<AdminIdentity[] | null>(null);
	let errorMessage = $state<string | null>(null);
	let forbidden = $state(false);
	// Same shared "which row is mid-request" pattern /pending uses — a
	// row can only ever be doing one of Reactivate/Delete at a time.
	let busyId = $state<string | null>(null);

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

	onMount(loadIdentities);

	function updateRow(updated: AdminIdentity) {
		identities = (identities ?? []).map((row) => (row.id === updated.id ? updated : row));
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
			errorMessage =
				error instanceof ApiError ? error.message : 'Could not delete this identity.';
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
						<td>{identity.email}</td>
						<td>{identity.actor_type}</td>
						<td>
							<span class={statusBadgeClass(identity.status)}>{identity.status}</span>
						</td>
						<td>
							{#each identity.roles as role (role)}
								<span class={roleBadgeClass(role)}>{role}</span>
							{/each}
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
