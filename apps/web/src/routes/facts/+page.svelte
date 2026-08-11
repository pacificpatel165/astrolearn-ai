<script lang="ts">
	// Batch-05 (Knowledge): the Admin-facing screen for the Fact/Topic
	// vertical — an add-a-Fact form (POST /facts, Admin-only) plus the
	// full list (GET /facts, Batch-03/04's backend). No topic filter UI
	// here on purpose — GET /facts?topic= exists (Batch-04), but the
	// filtering *screen* is Batch-06's job (learner-facing browse-by-topic).
	// This page shows everything, same "just give me everything" shape
	// /admin's identity table used before any filtering existed.
	//
	// No route guard — same pattern /admin already established: no
	// client-side role check gates rendering, the API's own 403 is what
	// actually enforces Admin-only for the add form. GET /facts succeeds
	// for any authenticated caller (Batch-03's access decision), so a
	// non-Admin who navigates here directly still sees the list; only
	// submitting the add form fails, with the 403 shown inline.
	import { onMount } from 'svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';

	type Fact = {
		id: string;
		content: string;
		topic: string;
		created_at: string;
	};

	let facts = $state<Fact[] | null>(null);
	let loadErrorMessage = $state<string | null>(null);

	let content = $state('');
	let topic = $state('');
	let addErrorMessage = $state<string | null>(null);
	let submitting = $state(false);

	async function loadFacts() {
		loadErrorMessage = null;

		try {
			facts = await authedFetch<Fact[]>('/facts');
		} catch (error) {
			loadErrorMessage = error instanceof ApiError ? error.message : 'Could not load facts.';
		}
	}

	onMount(() => {
		loadFacts();
	});

	async function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		addErrorMessage = null;
		submitting = true;

		try {
			const created = await authedFetch<Fact>('/facts', {
				method: 'POST',
				body: JSON.stringify({ content, topic })
			});

			// Prepend rather than re-fetching the whole list — the new Fact
			// is already the full response body, no reason to round-trip
			// again just to display what's already in hand.
			facts = [created, ...(facts ?? [])];
			content = '';
			topic = '';
		} catch (error) {
			// 403 (non-Admin) and 422 (empty/over-length content or topic —
			// FactContent/Topic's own real rules) both land here as an
			// ApiError with a real message already; no per-status branching
			// needed the way /admin's 403 handling needs its own
			// `forbidden` flag, since this error stays scoped to the form,
			// not the whole page.
			addErrorMessage = error instanceof ApiError ? error.message : 'Could not add that fact.';
		} finally {
			submitting = false;
		}
	}
</script>

<div class="card stack">
	<h1>Facts</h1>

	<form onsubmit={handleSubmit} class="stack">
		<div class="field">
			<label for="fact-content">Content</label>
			<textarea
				id="fact-content"
				bind:value={content}
				required
				maxlength="500"
				rows="3"
				placeholder="e.g. Mars has two moons: Phobos and Deimos."></textarea>
		</div>

		<div class="field">
			<label for="fact-topic">Topic</label>
			<input
				id="fact-topic"
				type="text"
				bind:value={topic}
				required
				maxlength="100"
				placeholder="e.g. Mars"
			/>
		</div>

		{#if addErrorMessage}
			<p class="alert alert-error" role="alert">{addErrorMessage}</p>
		{/if}

		<button class="btn" type="submit" disabled={submitting}>
			{submitting ? 'Adding…' : 'Add fact'}
		</button>
	</form>

	<hr />

	{#if loadErrorMessage}
		<p class="alert alert-error" role="alert">{loadErrorMessage}</p>
	{:else if facts === null}
		<p>Loading…</p>
	{:else if facts.length === 0}
		<p class="muted">No facts added yet.</p>
	{:else}
		<div class="table-scroll">
			<table class="table">
				<thead>
					<tr>
						<th>Content</th>
						<th>Topic</th>
						<th>Added</th>
					</tr>
				</thead>
				<tbody>
					{#each facts as fact (fact.id)}
						<tr>
							<td>{fact.content}</td>
							<td>{fact.topic}</td>
							<td>{new Date(fact.created_at).toLocaleString()}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{/if}
</div>
