<script lang="ts">
	// Batch-28: the Admin-only screen Batch-24 (require_admin) and
	// Batch-25 (GET /identities/pending, with roles) were built to
	// support — an Admin sees who's waiting for approval and can
	// activate them, without ever needing to copy an id by hand.
	//
	// No client-side "am I an Admin" check before rendering this page —
	// the server is the only place that decision is actually enforced
	// (require_admin), so the client just makes the call and reacts to
	// whatever comes back: 200 with data, or 403 if the caller isn't an
	// Admin. Trying to duplicate that check here would be redundant at
	// best and a stale, spoofable guess at worst.
	import { onMount } from 'svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { roleBadgeClass } from '$lib/role';

	type PendingIdentity = {
		id: string;
		email: string;
		actor_type: string;
		status: string;
		roles: string[];
		created_at: string;
	};

	let pending = $state<PendingIdentity[] | null>(null);
	let errorMessage = $state<string | null>(null);
	let forbidden = $state(false);
	// One "which row is mid-request" state shared by both actions, not
	// two — a row can only ever be doing one of Activate/Reject at a
	// time, and this keeps both buttons disabled together for that row
	// without needing to track which specific action is in flight.
	let busyId = $state<string | null>(null);

	async function loadPending() {
		errorMessage = null;
		forbidden = false;

		try {
			pending = await authedFetch<PendingIdentity[]>('/identities/pending');
		} catch (error) {
			if (error instanceof ApiError && error.status === 403) {
				// Logged in, but not an Admin — not the same situation as a
				// dead token (authedFetch already handles that one, a 401,
				// by redirecting to /login), so this gets its own in-page
				// message rather than bouncing the caller anywhere.
				forbidden = true;
			} else if (error instanceof ApiError) {
				errorMessage = error.message;
			}
		}
	}

	onMount(loadPending);

	async function handleActivate(id: string) {
		busyId = id;

		try {
			await authedFetch(`/identities/${id}/activate`, { method: 'POST' });
			// No refetch needed — an activated identity is no longer
			// PENDING_VERIFICATION, so it just needs to drop out of this
			// list, which filtering the already-loaded array does directly.
			pending = (pending ?? []).filter((identity) => identity.id !== id);
		} catch (error) {
			errorMessage =
				error instanceof ApiError ? error.message : 'Could not activate this identity.';
		} finally {
			busyId = null;
		}
	}

	// Batch-35: "reject" a pending signup. No dedicated reject use case
	// or endpoint exists — deliberately reuses POST
	// /identities/{id}/deactivate instead, since Identity.deactivate()
	// already works from any status (no "must currently be X"
	// precondition, unlike activate()), so calling it on a still-pending
	// identity is a legitimate, already-tested transition, not a misuse
	// of an endpoint meant for something else. Reversible in principle
	// (Identity.activate() allows DEACTIVATED -> ACTIVE, only LOCKED
	// blocks it) but not from this GUI today — a rejected identity drops
	// off this list the same way an activated one does, and there's no
	// screen yet to re-activate a deactivated identity by hand. Tracked,
	// not hidden: a real "manage any identity" admin screen is future
	// work, same as Role management (see MASTER_PROGRESS.md).
	async function handleReject(id: string, email: string) {
		if (
			!confirm(
				`Reject the registration for ${email}? This can be undone later, but not from this screen.`
			)
		) {
			return;
		}

		busyId = id;

		try {
			await authedFetch(`/identities/${id}/deactivate`, { method: 'POST' });
			pending = (pending ?? []).filter((identity) => identity.id !== id);
		} catch (error) {
			errorMessage = error instanceof ApiError ? error.message : 'Could not reject this identity.';
		} finally {
			busyId = null;
		}
	}
</script>

<div class="card stack">
	<h1>Pending approvals</h1>

	{#if forbidden}
		<p class="alert alert-error" role="alert">
			You don't have permission to view this page. Admin access required.
		</p>
	{:else if errorMessage}
		<p class="alert alert-error" role="alert">{errorMessage}</p>
	{:else if pending === null}
		<p>Loading…</p>
	{:else if pending.length === 0}
		<p class="muted">No identities are waiting for approval.</p>
	{:else}
		<table class="table">
			<thead>
				<tr>
					<th>Email</th>
					<th>Actor type</th>
					<th>Requested role</th>
					<th>Registered</th>
					<th></th>
				</tr>
			</thead>
			<tbody>
				{#each pending as identity (identity.id)}
					<tr>
						<td>{identity.email}</td>
						<td>{identity.actor_type}</td>
						<td>
							{#each identity.roles as role (role)}
								<span class={roleBadgeClass(role)}>{role}</span>
							{/each}
						</td>
						<td>{new Date(identity.created_at).toLocaleString()}</td>
						<td class="row">
							<button
								class="btn btn-sm"
								onclick={() => handleActivate(identity.id)}
								disabled={busyId === identity.id}
							>
								{busyId === identity.id ? 'Working…' : 'Activate'}
							</button>
							<button
								class="btn btn-danger btn-sm"
								onclick={() => handleReject(identity.id, identity.email)}
								disabled={busyId === identity.id}
							>
								{busyId === identity.id ? 'Working…' : 'Reject'}
							</button>
						</td>
					</tr>
				{/each}
			</tbody>
		</table>
	{/if}
</div>
