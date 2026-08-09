<script lang="ts">
	// Batch-27: the "does the token actually work" checkpoint — calls
	// GET /identities/me (Batch-23) with the stored bearer token. This is
	// the first place the frontend proves a round trip end to end:
	// register/activate an identity, log in here, land here, see real
	// data that came from Postgres through FastAPI through fetch.
	//
	// Batch-28: refactored to use authedFetch — token-attach and
	// dead-token handling (a 401 here means "log in again") now lives in
	// one shared place instead of being reimplemented per protected page.
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { clearToken } from '$lib/auth/session.svelte';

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
		try {
			identity = await authedFetch<IdentityResponse>('/identities/me');
		} catch (error) {
			// A 401 is already handled by authedFetch itself (token cleared,
			// redirected to /login) — anything that reaches here is some
			// other failure worth surfacing on the page.
			if (error instanceof ApiError && error.status === 401) {
				return;
			}

			errorMessage = error instanceof ApiError ? error.message : 'Could not load your identity.';
		}
	});

	async function handleLogout() {
		clearToken();
		await goto(resolve('/login'));
	}
</script>

{#if identity}
	<h1>Welcome, {identity.email}</h1>
	<p>Status: {identity.status}</p>
	<p><a href={resolve('/pending')}>Pending approvals</a></p>
	<button onclick={handleLogout}>Log out</button>
{:else if errorMessage}
	<p role="alert">{errorMessage}</p>
{:else}
	<p>Loading…</p>
{/if}
