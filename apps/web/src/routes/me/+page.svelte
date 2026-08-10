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
	import { roleBadgeClass } from '$lib/role';

	const identity = $derived(getCurrentIdentity());
	const loaded = $derived(isCurrentIdentityLoaded());
</script>

{#if !loaded}
	<p>Loading…</p>
{:else if identity}
	<div class="card stack">
		<!-- Batch-38b follow-up: role badge(s) moved up beside the welcome
		     line instead of sitting in their own row further down the
		     card — "who is this, and what's their role" reads as one
		     glance now, not two separate pieces of the page. -->
		<div class="row" style="justify-content: space-between;">
			<h1>Welcome, {identity.email}</h1>
			<span class="row">
				{#each identity.roles as role (role)}
					<span class={roleBadgeClass(role)}>{role}</span>
				{/each}
			</span>
		</div>
		<p>
			Status: <span class={statusBadgeClass(identity.status)}>{identity.status}</span>
		</p>
	</div>
{:else}
	<p class="alert alert-error" role="alert">
		Could not load your identity. Try <a href={resolve('/login')}>logging in</a> again.
	</p>
{/if}
