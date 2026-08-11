<script lang="ts">
	// Batch-06 (Knowledge): the learner-facing counterpart to /facts —
	// that page is Admin curation (add form + raw full list); this one is
	// read-only browsing for every authenticated identity, built around
	// Batch-04's GET /topics + GET /facts?topic= rather than the
	// unfiltered "everything" /facts shows. No add form, no route guard
	// needed for that reason (there's nothing here an unauthorized caller
	// could misuse) — same "server enforces, client just calls" pattern
	// every other page already follows.
	//
	// Two independent loads, not one: the topic list (for the picker) and
	// the fact list (for the current selection) come from different
	// endpoints and fail independently, so they get separate error state
	// rather than one that would blank the whole page if only one call
	// failed.
	import { onMount } from 'svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';

	type Fact = {
		id: string;
		content: string;
		topic: string;
		created_at: string;
	};

	let topics = $state<string[] | null>(null);
	let topicsErrorMessage = $state<string | null>(null);

	// null = "All topics" — GET /facts with no ?topic= at all, the same
	// unfiltered ListFacts /facts itself falls back to. Not an empty
	// string: a real Topic value can never be empty (FactContent/Topic's
	// own validation rules out empty), so null is unambiguous as "no
	// filter" and never collides with a real topic name.
	let selectedTopic = $state<string | null>(null);
	let facts = $state<Fact[] | null>(null);
	let factsErrorMessage = $state<string | null>(null);

	async function loadTopics() {
		topicsErrorMessage = null;

		try {
			topics = await authedFetch<string[]>('/topics');
		} catch (error) {
			topicsErrorMessage = error instanceof ApiError ? error.message : 'Could not load topics.';
		}
	}

	async function loadFacts(topic: string | null) {
		factsErrorMessage = null;
		facts = null;

		const path = topic === null ? '/facts' : `/facts?topic=${encodeURIComponent(topic)}`;

		try {
			facts = await authedFetch<Fact[]>(path);
		} catch (error) {
			factsErrorMessage = error instanceof ApiError ? error.message : 'Could not load facts.';
		}
	}

	onMount(() => {
		loadTopics();
		loadFacts(selectedTopic);
	});

	function selectTopic(topic: string | null) {
		if (topic === selectedTopic) return;
		selectedTopic = topic;
		loadFacts(topic);
	}
</script>

<div class="card stack">
	<h1>Browse by topic</h1>

	{#if topicsErrorMessage}
		<p class="alert alert-error" role="alert">{topicsErrorMessage}</p>
	{:else if topics === null}
		<p>Loading topics…</p>
	{:else if topics.length === 0}
		<p class="muted">No topics yet — check back once some Facts have been added.</p>
	{:else}
		<div class="topic-picker" role="group" aria-label="Filter by topic">
			<button
				class="topic-pill"
				class:topic-pill--active={selectedTopic === null}
				onclick={() => selectTopic(null)}
			>
				All
			</button>
			{#each topics as topic (topic)}
				<button
					class="topic-pill"
					class:topic-pill--active={selectedTopic === topic}
					onclick={() => selectTopic(topic)}
				>
					{topic}
				</button>
			{/each}
		</div>
	{/if}

	<hr />

	{#if factsErrorMessage}
		<p class="alert alert-error" role="alert">{factsErrorMessage}</p>
	{:else if facts === null}
		<p>Loading…</p>
	{:else if facts.length === 0}
		<p class="muted">
			{selectedTopic === null ? 'No facts added yet.' : `No facts tagged "${selectedTopic}" yet.`}
		</p>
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
