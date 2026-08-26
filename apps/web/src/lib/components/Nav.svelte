<script lang="ts">
	// Batch-06 follow-up (Prashant): the horizontal top-nav pill row
	// (Batch-38a onward) started truncating/horizontal-scrolling once a
	// sixth link (Facts, added this session) landed in one row alongside
	// the email and Log out, and every future batch (AI Intelligence,
	// Assessment) only adds more links, never fewer. A single row
	// fundamentally doesn't scale past ~5-6 items; a vertical list does.
	//
	// A logged-out caller has nothing to group (just brand + Log in/
	// Register) and no crowding problem, so that case keeps the original
	// horizontal top bar — two distinct layouts by design, not one
	// component awkwardly covering both. +layout.svelte picks the
	// matching page-shell class (`app-shell--sidebar` vs
	// `app-shell--topbar`) off the same `isLoggedIn()` check this
	// component uses to choose which markup to render, so the two never
	// drift out of sync.
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { isLoggedIn, clearToken } from '$lib/auth/session.svelte';
	import { getCurrentIdentity, clearCurrentIdentity } from '$lib/auth/current-identity.svelte';

	const identity = $derived(getCurrentIdentity());

	// Feedback from the sidebar redesign (Prashant): once logged in there
	// was no way to tell which page you were actually on — every link
	// looked the same whether current or not. Exact-match against the
	// current URL's pathname, not startsWith(): every route here is flat
	// (no /facts/123-style nesting yet), so exact match is unambiguous
	// and won't need revisiting until a route actually gains children.
	function isCurrent(path: string): boolean {
		return page.url.pathname === path;
	}

	async function handleLogout() {
		clearToken();
		clearCurrentIdentity();
		await goto(resolve('/login'));
	}
</script>

{#if isLoggedIn()}
	<aside class="sidebar">
		<!-- Prashant: this used to link to "/", which redirects a logged-in
		     caller straight to /topics — so the logo always "chose" Browse
		     topics, which reads wrong for a brand mark. /me is a neutral
		     "home base" (your own account: email/roles/status) that isn't
		     any one feature tab, and already exists — no new page needed.
		     Login itself still lands on /topics; only the logo's own
		     target changed. -->
		<a class="sidebar__brand" href={resolve('/me')}>
			<span aria-hidden="true">🪐</span>
			<span class="sidebar__brand-text">AstroLearn AI</span>
		</a>

		<nav class="sidebar__nav">
			<div class="sidebar__group">
				<p class="sidebar__group-label">Learn</p>
				<a
					class="sidebar__link"
					class:sidebar__link--active={isCurrent('/topics')}
					href={resolve('/topics')}
				>
					Browse topics
				</a>
				<!-- Batch 08: same ungated reasoning as Browse topics above —
				     POST /conversations/ask is open to any authenticated
				     identity (Batch 07's own access decision, by analogy with
				     GET /facts), not Student-only. -->
				<a
					class="sidebar__link"
					class:sidebar__link--active={isCurrent('/ask')}
					href={resolve('/ask')}
				>
					Ask a question
				</a>
				<!-- Batch E (Prashant): Study and My Progress are both
				     student-facing features (generating/taking quizzes,
				     viewing your own quiz history) — an Admin who was never
				     also given the Student role (registration defaults to
				     Student, but an Admin-only account can exist, e.g. the
				     seeded admin from scripts/seed_admin.py) shouldn't see
				     either in their nav. "Browse topics" stays ungated above
				     — it's general content browsing, not student-specific.
				     GUI-only: the underlying endpoints stay open to any
				     authenticated identity (Assessment Batch-03's own
				     design), so this hides the links, it doesn't enforce
				     anything a server-side check doesn't already allow. -->
				{#if identity?.roles.includes('Student')}
					<a
						class="sidebar__link"
						class:sidebar__link--active={isCurrent('/study')}
						href={resolve('/study')}
					>
						Study
					</a>
					<a
						class="sidebar__link"
						class:sidebar__link--active={isCurrent('/progress')}
						href={resolve('/progress')}
					>
						My Progress
					</a>
				{/if}
			</div>

			{#if identity?.roles.includes('Admin')}
				<div class="sidebar__group">
					<p class="sidebar__group-label">Admin</p>
					<a
						class="sidebar__link"
						class:sidebar__link--active={isCurrent('/pending')}
						href={resolve('/pending')}
					>
						Pending approvals
					</a>
					<a
						class="sidebar__link"
						class:sidebar__link--active={isCurrent('/admin')}
						href={resolve('/admin')}
					>
						Admin dashboard
					</a>
					<a
						class="sidebar__link"
						class:sidebar__link--active={isCurrent('/facts')}
						href={resolve('/facts')}
					>
						Facts
					</a>
					<!-- Batch 10: same Admin-only group as Facts above — Documents
					     is the upload/pipeline-monitoring screen for Vertical B
					     (POST /documents + the new GET /documents, both Admin-only,
					     Batch 10's own access decision). -->
					<a
						class="sidebar__link"
						class:sidebar__link--active={isCurrent('/admin/documents')}
						href={resolve('/admin/documents')}
					>
						Documents
					</a>
					<a
						class="sidebar__link"
						class:sidebar__link--active={isCurrent('/analytics')}
						href={resolve('/analytics')}
					>
						Analytics
					</a>
				</div>
			{/if}
		</nav>

		<div class="sidebar__account">
			{#if identity}
				<!-- Prashant: the email was static text — clicking it should
				     take you to your own account page. /me already exists
				     (Batch-27, "welcome, {email}" + roles/status) and needed
				     no changes, just a link to it that wasn't there before. -->
				<a
					class="sidebar__link sidebar__email"
					class:sidebar__link--active={isCurrent('/me')}
					href={resolve('/me')}
				>
					{identity.email}
				</a>
			{/if}
			<a
				class="sidebar__link"
				class:sidebar__link--active={isCurrent('/change-password')}
				href={resolve('/change-password')}
			>
				Change password
			</a>
			<button class="sidebar__link sidebar__link--button" onclick={handleLogout}>Log out</button>
		</div>
	</aside>
{:else}
	<nav class="topbar">
		<div class="topbar__inner">
			<a class="topbar__brand" href={resolve('/')}>
				<span aria-hidden="true">🪐</span>
				<span class="topbar__brand-text">AstroLearn AI</span>
			</a>

			<div class="topbar__links">
				<a class="topbar__link" href={resolve('/login')}>Log in</a>
				<a class="topbar__link" href={resolve('/register')}>Register</a>
			</div>
		</div>
	</nav>
{/if}

<style>
	/* @import must precede every other statement — see this file's own
	   git history (Batch-05 review) for the invalid-placement bug this
	   already caused once. Kept at the very top for that reason. */
	@import url('https://fonts.googleapis.com/css2?family=Great+Vibes&family=Dancing+Script:wght@700&display=swap');

	/* ------------------------------------------------------------ */
	/* Sidebar (logged in)                                           */
	/* ------------------------------------------------------------ */

	.sidebar {
		position: sticky;
		top: 0;
		align-self: flex-start;
		width: 240px;
		flex-shrink: 0;
		height: 100vh;
		overflow-y: auto;
		background: rgba(13, 11, 33, 0.85);
		border-right: 1px solid rgba(255, 255, 255, 0.12);
		display: flex;
		flex-direction: column;
		gap: var(--space-5);
		padding: var(--space-4) var(--space-3);
	}

	.sidebar__brand {
		display: inline-flex;
		align-items: center;
		gap: var(--space-2);
		text-decoration: none;
		padding: 0 var(--space-2);
	}

	.sidebar__brand-text {
		font-family: var(--font-sans);
		font-size: 1.15rem;
		font-weight: 700;
		white-space: nowrap;
		color: #ffffff;
		background: hsl(305, 100%, 54%);
		padding: 0.25rem 0.6rem;
		border-radius: 6px;
	}

	.sidebar__nav {
		display: flex;
		flex-direction: column;
		gap: var(--space-4);
		flex: 1;
	}

	.sidebar__group {
		display: flex;
		flex-direction: column;
		gap: var(--space-1);
	}

	.sidebar__group-label {
		margin: 0 0 var(--space-1);
		padding: 0 var(--space-2);
		font-size: 0.6875rem;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: rgba(255, 255, 255, 0.45);
	}

	.sidebar__link {
		display: block;
		width: 100%;
		text-align: left;
		color: rgba(255, 255, 255, 0.92);
		background: transparent;
		text-decoration: none;
		font-weight: 600;
		font-size: 0.875rem;
		padding: 0.45rem 0.6rem;
		border-radius: var(--radius);
		transition: background-color 0.12s ease;
	}

	.sidebar__link:hover {
		background: rgba(255, 255, 255, 0.12);
	}

	/* Current-page indicator — persistent, unlike :hover, and given a
	   left accent bar (not just a background tint) so it's still
	   distinguishable from a hover on an inactive link right next to it. */
	.sidebar__link--active {
		background: rgba(91, 79, 219, 0.45);
		color: #ffffff;
		box-shadow: inset 3px 0 0 var(--color-primary);
	}

	.sidebar__link--active:hover {
		background: rgba(91, 79, 219, 0.55);
	}

	/* Button-specific reset — Log out is a <button>, not an <a>, so it
	   needs its own border/font/cursor reset to look identical to the
	   sidebar__link <a>s around it instead of a browser-default button. */
	.sidebar__link--button {
		border: none;
		font: inherit;
		cursor: pointer;
	}

	.sidebar__account {
		display: flex;
		flex-direction: column;
		gap: var(--space-1);
		padding-top: var(--space-3);
		border-top: 1px solid rgba(255, 255, 255, 0.12);
	}

	/* Layered on top of .sidebar__link (same element now, not just a
	   plain <span>) — only overrides what needs to look different: a
	   smaller, muted, truncating label instead of a full-size nav link.
	   Deliberately doesn't touch padding, so it stays exactly as
	   clickable/hoverable as every other sidebar link. */
	.sidebar__email {
		font-size: 0.8125rem;
		color: rgba(255, 255, 255, 0.65);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.sidebar__email.sidebar__link--active {
		color: #ffffff;
	}

	/* ------------------------------------------------------------ */
	/* Top bar (logged out) — the pre-sidebar Nav, unchanged in look,     */
	/* just renamed from .nav* to .topbar* now that it's only one of      */
	/* two possible shells instead of the only one.                       */
	/* ------------------------------------------------------------ */

	.topbar {
		position: sticky;
		top: 0;
		z-index: 100;
		width: 100%;
		background: rgba(13, 11, 33, 0.75);
		border-bottom: 1px solid rgba(255, 255, 255, 0.12);
	}

	.topbar__inner {
		max-width: 1100px;
		margin: 0 auto;
		padding: var(--space-3) var(--space-5);
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: nowrap;
		gap: var(--space-4);
	}

	.topbar__brand {
		display: inline-flex;
		align-items: center;
		gap: var(--space-2);
		text-decoration: none;
		flex-shrink: 0;
	}

	.topbar__brand-text {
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

	.topbar__links {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		flex-wrap: nowrap;
	}

	.topbar__link {
		display: inline-block;
		color: var(--color-text);
		background: rgba(255, 255, 255, 0.92);
		text-decoration: none;
		font-weight: 600;
		font-size: 0.875rem;
		white-space: nowrap;
		padding: 0.3rem 0.75rem;
		border-radius: 999px;
		transition: background-color 0.12s ease;
	}

	.topbar__link:hover {
		background: #8ecdf7;
		color: #0d0b21;
	}
</style>
