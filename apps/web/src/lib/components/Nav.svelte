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
		<a class="nav__brand" href={resolve('/')}>
			<span aria-hidden="true">🪐</span>
			<span class="nav__brand-text">AstroLearn AI</span>
		</a>

		<div class="nav__links">
			{#if isLoggedIn()}
				{#if identity}
					<span class="nav__email muted">{identity.email}</span>
					{#if identity.roles.includes('Admin')}
						<a class="nav__link" href={resolve('/pending')}>Pending approvals</a>
						<a class="nav__link" href={resolve('/admin')}>Admin dashboard</a>
						<a class="nav__link" href={resolve('/facts')}>Facts</a>
					{/if}
				{/if}
				<a class="nav__link" href={resolve('/change-password')}>Change password</a>
				<button class="nav__link nav__link--button" onclick={handleLogout}>Log out</button>
			{:else}
				<a class="nav__link" href={resolve('/login')}>Log in</a>
				<a class="nav__link" href={resolve('/register')}>Register</a>
			{/if}
		</div>
	</div>
</nav>

<style>
	/* Moved to the top of this block — CSS requires @import to precede
	   every other statement (only @charset or an empty @layer may come
	   first). It previously sat between .nav__inner and the brand rules
	   below, which is invalid placement; Vite/PostCSS warned on every
	   recompile but didn't hard-fail, so it went unnoticed until now. */
	@import url('https://fonts.googleapis.com/css2?family=Great+Vibes&family=Dancing+Script:wght@700&display=swap');

	/* Batch-38b: was a solid var(--color-surface) (white) bar — with a
	   full-page space illustration now behind every route (see app.css's
	   body background), an opaque white bar at the top looked like a
	   disconnected strip pasted over the image instead of part of the
	   same page.

	   Batch-38b follow-up #3: the "frosted glass" backdrop-filter: blur()
	   this had is gone — expensive to recompute on every scroll frame,
	   which is what was actually causing the reported freezing, not
	   position. Solid near-opaque background gets the same look for free.

	   Batch-38b follow-up #4 ("professional nav bar"): now `position:
	   sticky; top: 0`, so the bar stays visible while the page scrolls
	   underneath it instead of disappearing off the top — this is what
	   "the nav bar gets hidden when I scroll down" was reporting. Safe to
	   make sticky now that the blur is gone above: sticky/fixed
	   positioning is exactly what made the old blurred version expensive
	   (recomputing the blur against a background that's constantly
	   changing underneath a pinned element); a plain solid background has
	   no such cost, so this doesn't reintroduce the freeze. z-index keeps
	   it above page content and the background image as things scroll
	   past underneath. */
	.nav {
		position: sticky;
		top: 0;
		z-index: 100;
		background: rgba(13, 11, 33, 0.75);
		border-bottom: 1px solid rgba(255, 255, 255, 0.12);
	}

	/* Batch-38b follow-up #4: widened from 720px (the content column's
	   width) to the full bar — a "professional" top nav runs edge to
	   edge with its own internal max-width, it doesn't get squeezed to
	   match how wide the page content underneath happens to be. Brand
	   pinned left, links pinned right, single row always. */
	.nav__inner {
		max-width: 1100px;
		margin: 0 auto;
		padding: var(--space-3) var(--space-5);
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: nowrap;
		gap: var(--space-4);
	}

	/* Batch-38b follow-up #4: brand no longer wraps onto two lines
	   ("AstroLearn" / "AI") when the row is tight — that happened
	   because the pill's text was allowed to wrap like any other inline
	   text. `white-space: nowrap` plus `flex-shrink: 0` keeps it one
	   line and keeps it from being squeezed by the links growing next to
	   it; the telescope emoji moved in front of the name, a more typical
	   "icon then wordmark" reading order for a brand mark. */
	.nav__brand {
		display: inline-flex;
		align-items: center;
		gap: var(--space-2);
		text-decoration: none;
		flex-shrink: 0;
	}

	.nav__brand-text {
		font-family: var(--font-sans);
		font-size: 1.5rem;
		font-weight: 700;
		line-height: 1;
		white-space: nowrap;
		color: #ffffff;
		background: hsl(305, 100%, 54%);
		padding: 0.25rem 0.6rem;
		border-radius: 6px;
	}

	/* Batch-38b follow-up #3/#4: on a normal desktop width this simply
	   fits — the widened .nav__inner above gives the links row enough
	   room even for an Admin's extra "Pending approvals" link. On a
	   narrow viewport it scrolls horizontally instead of wrapping onto a
	   second row (which is what pushed "Log out" underneath everything
	   else in the screenshot) or shrinking unpredictably. */
	.nav__links {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		flex-wrap: nowrap;
		overflow-x: auto;
		scrollbar-width: none;
	}

	.nav__links::-webkit-scrollbar {
		display: none;
	}

	.nav__email {
		font-size: 0.875rem;
		color: rgba(255, 255, 255, 0.65);
		white-space: nowrap;
		flex-shrink: 0;
	}

	/* Batch-38b follow-up #2: every clickable nav item gets a background
	   pill, not just text-colored links — consistent with Log out and
	   the brand mark's own highlight. Log in / Register / Pending
	   approvals / Change password all use this shared class instead of
	   bare <a> styling, so any nav link added later automatically
	   matches instead of needing its own one-off style. */
	.nav__link {
		display: inline-block;
		color: var(--color-text);
		background: rgba(255, 255, 255, 0.92);
		text-decoration: none;
		font-weight: 600;
		font-size: 0.875rem;
		white-space: nowrap;
		flex-shrink: 0;
		padding: 0.3rem 0.75rem;
		border-radius: 999px;
		transition: background-color 0.12s ease;
	}

	/* Button-specific reset — Log out is a <button>, not an <a>, so it
	   needs its own border/font/cursor reset to look identical to the
	   nav__link <a>s around it instead of a browser-default button. */
	.nav__link--button {
		border: none;
		font: inherit;
		cursor: pointer;
	}

	/* A clearly "selected/active" hover, not just a faint brightening —
	   bright light-blue background, matching Log in/Register's own link
	   color elsewhere, so it reads as "you're about to click this," not
	   a barely-there hover state. */
	.nav__link:hover {
		background: #8ecdf7;
		color: #0d0b21;
	}
</style>
