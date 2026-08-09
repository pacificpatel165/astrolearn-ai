<script lang="ts">
	// Batch-27: the "does the token actually work" checkpoint — calls
	// GET /identities/me (Batch-23) with the stored bearer token. This is
	// the first place the frontend proves a round trip end to end:
	// register/activate an identity, log in here, land here, see real
	// data that came from Postgres through FastAPI through fetch.
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { apiFetch, ApiError } from '$lib/api/client';
	import { getToken, clearToken } from '$lib/auth/session.svelte';

	type IdentityResponse = {
		id: string;
		email: string;
		actor_type: string;
		status: string;
		created_at: string;
	};

	let identity = $state<IdentityResponse | null>(null);
	let errorMessage = $state<string | null>(null);

	onMount(async () => {
		const token = getToken();

		if (token === null) {
			await goto('/login');
			return;
		}

		try {
			identity = await apiFetch<IdentityResponse>('/identities/me', {
				headers: { Authorization: `Bearer ${token}` }
			});
		} catch (error) {
			if (error instanceof ApiError && error.status === 401) {
				// The stored token is expired, forged, or points at an
				// identity that no longer exists — get_current_identity's
				// three collapsed failure modes (Batch-23). Whatever the
				// cause, it's no longer usable, so drop it and send the
				// caller back to log in again rather than show a dead page.
				clearToken();
				await goto('/login');
				return;
			}

			errorMessage = error instanceof ApiError ? error.message : 'Could not load your identity.';
		}
	});

	async function handleLogout() {
		clearToken();
		await goto('/login');
	}
</script>

{#if identity}
	<h1>Welcome, {identity.email}</h1>
	<p>Status: {identity.status}</p>
	<button onclick={handleLogout}>Log out</button>
{:else if errorMessage}
	<p role="alert">{errorMessage}</p>
{:else}
	<p>Loading…</p>
{/if}
