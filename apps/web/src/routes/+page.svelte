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
</script>

<div class="center-viewport">
	<div class="card">
		<h1>Welcome to AstroLearn AI</h1>
		<p class="muted">
			A learning assistant for astronomy — quizzes, flashcards, and guided study, built as a
			hands-on Domain-Driven Design project.
		</p>
	</div>
</div>
