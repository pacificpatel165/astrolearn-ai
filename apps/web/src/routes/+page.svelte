<script lang="ts">
	// Batch-38a: previously the raw SvelteKit scaffold welcome text, with
	// its own Log in/Register links — those links now live in Nav (every
	// page has them), so this page's only job is a short, real welcome
	// instead of boilerplate that never got replaced.
	//
	// Batch-38b: the background image now lives globally on `body`
	// (app.css) rather than a per-page `.hero.starfield` wrapper — this
	// page only adds `.center-viewport` to vertically center its one
	// card in the space it has.
	//
	// Batch-38d follow-up: the welcome card is now draggable, purely so
	// the astronomy illustration behind it can actually be seen and
	// moved around, not permanently hidden under the card. Pointer
	// events (not just mouse — these also fire for touch/pen) drive a
	// simple `translate(x, y)` offset kept in `$state`; the card's
	// normal centered layout position is untouched, `transform` only
	// moves it visually, which is what keeps this simple (no manual
	// left/top math, no leaving the flex-centered layout at all).
	// Scoped to this one page — every other card in the app stays put,
	// this is a playful welcome-page-only touch, not a new interaction
	// pattern for the rest of the GUI.
	// Sidebar follow-up (Prashant): a logged-in caller landing on "/"
	// (e.g. clicking the sidebar brand) got this marketing/welcome card
	// centered in the narrower space next to the sidebar — visibly
	// off-center from the full viewport, not a good look, and this page
	// (drag-to-peek Easter egg included) doesn't serve a logged-in caller
	// the way it serves a first-time visitor anyway. Redirects to
	// /topics instead, same "guest-only landing" pattern /login and
	// /register already follow in spirit (they're reachable regardless
	// of auth state today, but this is the first page to actually divert
	// a logged-in caller elsewhere). Client-side redirect only, checked
	// on mount — this project has no server-enforced route guards
	// anywhere, consistent with every other page.
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { isLoggedIn } from '$lib/auth/session.svelte';

	onMount(() => {
		if (isLoggedIn()) {
			goto(resolve('/topics'));
		}
	});

	let offsetX = $state(0);
	let offsetY = $state(0);
	let dragging = $state(false);
	// Batch-38d follow-up #2: accordion-style minimize/expand, on top of
	// the drag.
	let expanded = $state(true);

	let pointerStartX = 0;
	let pointerStartY = 0;
	let originStartX = 0;
	let originStartY = 0;

	function handlePointerDown(event: PointerEvent) {
		// Bug fix: without this check, pointerdown on the Re-center or
		// minimize/expand *buttons* (both live inside this same card)
		// bubbles up here first and this handler starts a drag and calls
		// setPointerCapture on the card — which then swallows the
		// button's own click, so it visibly never fires. Anything inside
		// a <button> is excluded from starting a drag; every other part
		// of the card still drags exactly as before.
		if ((event.target as HTMLElement).closest('button')) {
			return;
		}

		dragging = true;
		pointerStartX = event.clientX;
		pointerStartY = event.clientY;
		originStartX = offsetX;
		originStartY = offsetY;
		(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
	}

	function handlePointerMove(event: PointerEvent) {
		if (!dragging) return;
		offsetX = originStartX + (event.clientX - pointerStartX);
		offsetY = originStartY + (event.clientY - pointerStartY);
	}

	function handlePointerUp() {
		dragging = false;
	}

	function resetPosition() {
		offsetX = 0;
		offsetY = 0;
	}

	function toggleExpanded() {
		expanded = !expanded;
	}
</script>

<div class="center-viewport">
	<!-- Batch-38d follow-up #3: the a11y warning here (Svelte's
	     `a11y_no_static_element_interactions`) fires because this <div>
	     has pointer handlers without a matching keyboard interaction —
	     normally a real accessibility gap. Deliberately ignored, not
	     silently worked around, for a specific reason: dragging is a
	     playful *bonus* on this one welcome card, not the only way to
	     reach anything — every real control (Minimize/Expand, Re-center,
	     and every actual nav link) is a proper <button>/<a>, fully
	     keyboard-reachable on its own, regardless of whether the card
	     itself can also be dragged. Building full keyboard-driven drag
	     support (arrow keys to nudge, etc.) for a decorative easter egg
	     would be effort with no real accessibility payoff — see
	     CLAUDE.md's "optimize for learning-per-effort" framing. -->
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div
		class="card card--floating"
		class:card--dragging={dragging}
		class:card--collapsed={!expanded}
		style="transform: translate({offsetX}px, {offsetY}px);"
		onpointerdown={handlePointerDown}
		onpointermove={handlePointerMove}
		onpointerup={handlePointerUp}
		onpointercancel={handlePointerUp}
	>
		<div class="card__header">
			<p class="card__drag-hint muted">🖐️ Drag me to peek behind</p>
			<button
				type="button"
				class="btn btn-secondary btn-sm"
				onclick={toggleExpanded}
				aria-expanded={expanded}
			>
				{expanded ? '▾ Minimize' : '▸ Expand'}
			</button>
		</div>

		{#if expanded}
			<h1 class="card__title">🔭 Welcome to AstroLearn&nbsp;AI ✨</h1>
			<p class="card__tagline">🌌 Explore the cosmos, one lesson at a time 🌠</p>
			<p class="muted">
				A learning assistant for astronomy, built as a hands-on Domain-Driven Design project:
			</p>
			<ul class="card__offerings muted">
				<li>🪐 Quizzes</li>
				<li>🃏 Flashcards</li>
				<li>🚀 Guided study</li>
			</ul>
			<p class="card__signoff">☄️ Curious minds welcome. Let's touch the stars. 🌟</p>
		{:else}
			<h1 class="card__title-collapsed">🔭 AstroLearn AI</h1>
		{/if}

		{#if offsetX !== 0 || offsetY !== 0}
			<button type="button" class="btn btn-secondary btn-sm" onclick={resetPosition}>
				Re-center
			</button>
		{/if}
	</div>
</div>

<style>
	/* Batch-38d follow-up #3: same webfont Nav.svelte's brand mark uses —
	   loaded again here (harmless duplicate @import, browsers dedupe by
	   URL) rather than assumed-available from that other component, so
	   this page's styling doesn't quietly depend on Nav having rendered
	   first. */
	@import url('https://fonts.googleapis.com/css2?family=Great+Vibes&family=Dancing+Script:wght@700&display=swap');

	.card--floating {
		cursor: grab;
		/* No transition while actively dragging (must track the pointer
		   exactly, 1:1); a short one once released, so letting go,
		   Re-center-ing, or minimizing/expanding eases instead of
		   snapping instantly. */
		transition:
			transform 0.2s ease,
			max-width 0.2s ease,
			padding 0.2s ease;
		touch-action: none;
		user-select: none;
	}

	.card--floating.card--dragging {
		cursor: grabbing;
		transition: none;
	}

	.card--collapsed {
		max-width: 260px;
		padding: var(--space-3) var(--space-4);
	}

	.card__header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-2);
		margin-bottom: var(--space-2);
	}

	.card__drag-hint {
		font-size: 0.75rem;
		margin: 0;
	}

	.card__title-collapsed {
		margin: 0;
		font-size: 1.125rem;
	}

	/* Batch-38d follow-up #3: a splash of color and personality on the
	   one page whose whole job is making a first impression — cursive
	   script (matching Nav's brand mark) on a gradient fill via
	   `background-clip: text`, instead of a single flat color. */
	.card__title {
		font-family: 'Dancing Script', cursive, var(--font-sans);
		font-size: 1.85rem;
		font-weight: 700;
		line-height: 1.15;
		margin: 0 0 var(--space-2);
		background: linear-gradient(90deg, #7c3aed, #ec4899, #f59e0b);
		background-clip: text;
		-webkit-background-clip: text;
		color: transparent;
	}

	.card__tagline {
		font-family: 'Dancing Script', cursive, var(--font-sans);
		font-size: 1.25rem;
		font-weight: 700;
		color: var(--color-primary);
		margin: 0 0 var(--space-3);
	}

	.card__offerings {
		list-style: none;
		margin: var(--space-2) 0 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		align-items: center;
		text-align: center;
		gap: var(--space-1);
	}

	.card__signoff {
		font-family: 'Dancing Script', cursive, var(--font-sans);
		font-size: 1.1rem;
		color: #ad1a5f;
		margin: var(--space-3) 0 0;
	}
</style>
