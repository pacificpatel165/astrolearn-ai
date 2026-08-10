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

	let { children } = $props();

	onMount(refreshCurrentIdentity);
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<Nav />

<main class="page">
	{@render children()}
</main>
