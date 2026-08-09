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
	let activatingId = $state<string | null>(null);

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
		activatingId = id;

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
			activatingId = null;
		}
	}
</script>

<h1>Pending approvals</h1>

{#if forbidden}
	<p role="alert">You don't have permission to view this page. Admin access required.</p>
{:else if errorMessage}
	<p role="alert">{errorMessage}</p>
{:else if pending === null}
	<p>Loading…</p>
{:else if pending.length === 0}
	<p>No identities are waiting for approval.</p>
{:else}
	<table>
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
					<td>{identity.roles.join(', ')}</td>
					<td>{new Date(identity.created_at).toLocaleString()}</td>
					<td>
						<button
							onclick={() => handleActivate(identity.id)}
							disabled={activatingId === identity.id}
						>
							{activatingId === identity.id ? 'Activating…' : 'Activate'}
						</button>
					</td>
				</tr>
			{/each}
		</tbody>
	</table>
{/if}
