<script lang="ts">
	// Batch-38a: the shell every page now renders inside — global
	// stylesheet import (Batch-38a's app.css, this project's first),
	// the shared Nav bar, and a consistent `.page` content wrapper.
	//
	// Loads the caller's own identity once here, on mount, rather than
	// per-page — see $lib/auth/current-identity.svelte.ts's own comment
	// for why Nav needs this centralized. `onMount` (client-only), not a
	// SvelteKit `load` function — consistent with every other data fetch
	// in this app so far (authedFetch calls happen in onMount on every
	// existing page), not a new pattern introduced just for this.
	import '../app.css';
	import { onMount } from 'svelte';
	import favicon from '$lib/assets/favicon.svg';
	import Nav from '$lib/components/Nav.svelte';
	import { refreshCurrentIdentity } from '$lib/auth/current-identity.svelte';
	import { isLoggedIn } from '$lib/auth/session.svelte';

	let { children } = $props();

	onMount(refreshCurrentIdentity);
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<!-- Sidebar (logged in) needs a row shell — sidebar beside content.
     Top bar (logged out) needs a column shell — bar above content.
     Nav.svelte picks the same isLoggedIn() branch to decide which of
     the two it renders, so this stays in sync with it automatically
     rather than needing its own separate flag threaded through. -->
<div
	class="app-shell"
	class:app-shell--sidebar={isLoggedIn()}
	class:app-shell--topbar={!isLoggedIn()}
>
	<Nav />

	<main class="page">
		{@render children()}
	</main>
</div>
