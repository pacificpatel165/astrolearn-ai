<script lang="ts">
	// Batch-27: the "does the token actually work" checkpoint — calls
	// GET /identities/me (Batch-23) with the stored bearer token. This is
	// the first place the frontend proves a round trip end to end:
	// register/activate an identity, log in here, land here, see real
	// data that came from Postgres through FastAPI through fetch.
	//
	// Batch-38a: no longer does its own fetch — reads the shared
	// current-identity store instead (populated once by the root
	// layout's onMount, see that store's own comment for why), same data
	// Nav itself reads. "Pending approvals", "Change password", and "Log
	// out" all moved into Nav, available from every page now instead of
	// only this one — this page's job narrows to just showing the
	// caller's own profile.
	import { resolve } from '$app/paths';
	import {
		getCurrentIdentity,
		isCurrentIdentityLoaded
	} from '$lib/auth/current-identity.svelte';
	import { statusBadgeClass } from '$lib/status';

	const identity = $derived(getCurrentIdentity());
	const loaded = $derived(isCurrentIdentityLoaded());
</script>

{#if !loaded}
	<p>Loading…</p>
{:else if identity}
	<div class="card stack">
		<h1>Welcome, {identity.email}</h1>
		<p>
			Status: <span class={statusBadgeClass(identity.status)}>{identity.status}</span>
		</p>
		<p class="row">
			{#each identity.roles as role (role)}
				<span class="badge">{role}</span>
			{/each}
		</p>
	</div>
{:else}
	<p class="alert alert-error" role="alert">
		Could not load your identity. Try <a href={resolve('/login')}>logging in</a> again.
	</p>
{/if}
