<script lang="ts">
	// Batch-38a: every page previously had to build its own way back to
	// "home" and its own log-out button (only /me actually had one) —
	// this is the one navigation surface every route shares, rendered
	// once from the root +layout.svelte rather than per-page.
	//
	// Role-aware, not just login-aware: "Pending approvals" only appears
	// for a caller whose own roles (from the shared current-identity
	// store, not a duplicate fetch — see that module's own comment)
	// include "Admin" — same rule /me itself has applied since Batch-33b,
	// just centralized here now instead of only living on that one page.
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { isLoggedIn, clearToken } from '$lib/auth/session.svelte';
	import { getCurrentIdentity, clearCurrentIdentity } from '$lib/auth/current-identity.svelte';

	const identity = $derived(getCurrentIdentity());

	async function handleLogout() {
		clearToken();
		clearCurrentIdentity();
		await goto(resolve('/login'));
	}
</script>

<nav class="nav">
	<div class="nav__inner">
		<a class="nav__brand" href={resolve('/')}>AstroLearn AI</a>

		<div class="nav__links">
			{#if isLoggedIn()}
				{#if identity}
					<span class="nav__email muted">{identity.email}</span>
					{#if identity.roles.includes('Admin')}
						<a href={resolve('/pending')}>Pending approvals</a>
					{/if}
				{/if}
				<a href={resolve('/change-password')}>Change password</a>
				<button class="btn btn-secondary btn-sm" onclick={handleLogout}>Log out</button>
			{:else}
				<a href={resolve('/login')}>Log in</a>
				<a href={resolve('/register')}>Register</a>
			{/if}
		</div>
	</div>
</nav>

<style>
	/* Batch-38b: was a solid var(--color-surface) (white) bar — with a
	   full-page space illustration now behind every route (see app.css's
	   body background), an opaque white bar at the top looked like a
	   disconnected strip pasted over the image instead of part of the
	   same page. Translucent + blurred dark bar instead, so it reads as
	   floating over the backdrop rather than covering it. */
	.nav {
		background: rgba(13, 11, 33, 0.55);
		backdrop-filter: blur(8px);
		border-bottom: 1px solid rgba(255, 255, 255, 0.12);
	}

	.nav__inner {
		max-width: 720px;
		margin: 0 auto;
		padding: var(--space-3) var(--space-4);
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: var(--space-2);
	}

	.nav__brand {
		font-weight: 700;
		font-size: 1.125rem;
		color: #ffffff;
		text-decoration: none;
	}

	.nav__links {
		display: flex;
		align-items: center;
		gap: var(--space-4);
	}

	.nav__links :global(a) {
		color: rgba(255, 255, 255, 0.85);
	}

	.nav__links :global(a:hover) {
		color: #ffffff;
	}

	.nav__email {
		font-size: 0.875rem;
		color: rgba(255, 255, 255, 0.65);
	}
</style>
