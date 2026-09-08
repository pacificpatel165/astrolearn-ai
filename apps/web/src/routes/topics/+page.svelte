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
	//
	// Batch 20 (Integration Domain, Milestone 9): adds a third,
	// independent load — today's Astronomy Picture of the Day
	// (GET /integration/apod), confirmed via AskUserQuestion to live on
	// this page rather than a new standalone route. Same "own error
	// state, doesn't blank the rest of the page" reasoning the topics/
	// facts split already established, now applied a third time. The
	// Admin-only "Refresh" button (POST /integration/apod/refresh) uses
	// the same `getCurrentIdentity()?.roles.includes('Admin')` check
	// Nav.svelte/ask/+page.svelte already use, not a server round trip —
	// the endpoint itself is still the real gate (require_admin), this
	// is purely "don't show a button a non-Admin caller would just get a
	// 403 from."
	import { onMount } from 'svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { getCurrentIdentity } from '$lib/auth/current-identity.svelte';

	type Fact = {
		id: string;
		content: string;
		topic: string;
		created_at: string;
	};

	type Apod = {
		date: string;
		title: string;
		explanation: string;
		url: string;
		media_type: string;
	};

	const currentIdentity = $derived(getCurrentIdentity());

	let apod = $state<Apod | null>(null);
	let apodErrorMessage = $state<string | null>(null);
	let refreshing = $state(false);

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

	async function loadApod() {
		apodErrorMessage = null;

		try {
			apod = await authedFetch<Apod>('/integration/apod');
		} catch (error) {
			apodErrorMessage =
				error instanceof ApiError ? error.message : "Could not load today's picture.";
		}
	}

	async function handleRefreshApod() {
		refreshing = true;
		apodErrorMessage = null;

		try {
			apod = await authedFetch<Apod>('/integration/apod/refresh', { method: 'POST' });
		} catch (error) {
			apodErrorMessage =
				error instanceof ApiError ? error.message : "Could not refresh today's picture.";
		} finally {
			refreshing = false;
		}
	}

	onMount(() => {
		loadTopics();
		loadFacts(selectedTopic);
		loadApod();
	});

	function selectTopic(topic: string | null) {
		if (topic === selectedTopic) return;
		selectedTopic = topic;
		loadFacts(topic);
	}
</script>

<div class="card stack">
	<div class="apod-header">
		<h2>Astronomy Picture of the Day</h2>
		{#if currentIdentity?.roles.includes('Admin')}
			<button class="btn btn-secondary btn-sm" onclick={handleRefreshApod} disabled={refreshing}>
				{refreshing ? 'Refreshing…' : 'Refresh'}
			</button>
		{/if}
	</div>

	{#if apodErrorMessage}
		<p class="alert alert-error" role="alert">{apodErrorMessage}</p>
	{:else if apod === null}
		<p>Loading…</p>
	{:else}
		<div class="apod-body">
			{#if apod.media_type === 'image' && apod.url}
				<img class="apod-image" src={apod.url} alt={apod.title} />
			{:else if apod.url}
				<p>
					<!--
						apod.url is NASA's own external video URL, not an internal
						SvelteKit route — resolve() only type-checks this app's own
						route params and doesn't accept an arbitrary external URL,
						so there's nothing for it to wrap here. Found only now
						because CI's `npm run lint` (Milestone 10, Batch 01) is the
						first time this rule has ever actually run against this file.
					-->
					<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -->
					<a href={apod.url} target="_blank" rel="noopener noreferrer">Watch today's video</a>
				</p>
			{/if}
			<h3>{apod.title}</h3>
			<p class="muted">{new Date(apod.date).toLocaleDateString()}</p>
			<p>{apod.explanation}</p>
		</div>
	{/if}
</div>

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

<style>
	.apod-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-2);
	}

	.apod-header h2 {
		margin: 0;
	}

	.apod-body h3 {
		margin-bottom: 0;
	}

	.apod-image {
		max-width: 100%;
		border-radius: var(--radius);
	}
</style>
