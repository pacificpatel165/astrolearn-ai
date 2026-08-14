<script lang="ts">
	// Batch C: the learner-facing counterpart to Batch B's
	// `POST /analytics/quiz-attempts` — "his progress report should be
	// displayed to him" (Prashant, 2026-08-13). Same `GET /topics` +
	// pill-picker pattern `/study` already established, but with an
	// "All topics" option added back (unlike `/study`, where generation
	// is always scoped to one topic — here, seeing every topic at once
	// is the natural default view).
	//
	// "Refreshed if choose same topic" (Prashant's explicit requirement):
	// unlike `/study`'s `selectTopic`, this page's own `selectTopic`
	// does NOT early-return when the clicked pill is already selected —
	// clicking the same topic again still re-fetches. There's no caching
	// layer anywhere in this codebase, so every fetch already reflects
	// the latest recorded attempts; this just makes sure a re-click
	// actually triggers that fetch instead of being a no-op.
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';

	type TopicProgress = {
		topic: string;
		attempted: number;
		passed: number;
		failed: number;
	};

	type MyProgressResponse = { topics: TopicProgress[] };

	const ALL_TOPICS = null;

	let topics = $state<string[] | null>(null);
	let topicsErrorMessage = $state<string | null>(null);
	let selectedTopic = $state<string | null>(ALL_TOPICS);

	let progressLoading = $state(false);
	let progressErrorMessage = $state<string | null>(null);
	let progress = $state<TopicProgress[] | null>(null);

	async function loadTopics() {
		topicsErrorMessage = null;

		try {
			topics = await authedFetch<string[]>('/topics');
		} catch (error) {
			topicsErrorMessage = error instanceof ApiError ? error.message : 'Could not load topics.';
		}
	}

	async function loadProgress() {
		progressErrorMessage = null;
		progressLoading = true;

		try {
			const query = selectedTopic === null ? '' : `?topic=${encodeURIComponent(selectedTopic)}`;
			const result = await authedFetch<MyProgressResponse>(
				`/analytics/quiz-attempts/me/progress${query}`
			);

			progress = result.topics;
		} catch (error) {
			progressErrorMessage =
				error instanceof ApiError ? error.message : 'Could not load your progress.';
		} finally {
			progressLoading = false;
		}
	}

	onMount(() => {
		loadTopics();
		loadProgress();
	});

	// Deliberately no `if (topic === selectedTopic) return;` guard here —
	// see this file's own script-block docstring above.
	function selectTopic(topic: string | null) {
		selectedTopic = topic;
		loadProgress();
	}
</script>

<div class="card stack">
	<h1>My Progress</h1>
	<p class="muted">Your quiz results, grouped by topic.</p>

	{#if topicsErrorMessage}
		<p class="alert alert-error" role="alert">{topicsErrorMessage}</p>
	{:else if topics === null}
		<p>Loading topics…</p>
	{:else}
		<div class="topic-picker" role="group" aria-label="Filter by topic">
			<button
				class="topic-pill"
				class:topic-pill--active={selectedTopic === ALL_TOPICS}
				onclick={() => selectTopic(ALL_TOPICS)}
			>
				All topics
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
</div>

<div class="card stack">
	{#if progressErrorMessage}
		<p class="alert alert-error" role="alert">{progressErrorMessage}</p>
	{:else if progressLoading}
		<p>Loading progress…</p>
	{:else if progress === null}
		<!-- Nothing loaded yet — onMount's loadProgress() hasn't resolved. -->
	{:else if progress.length === 0}
		<p class="muted">
			No quiz attempts recorded {selectedTopic === ALL_TOPICS ? 'yet' : `for ${selectedTopic}`} — head
			to <a href={resolve('/study')}>Study</a> to take a quiz.
		</p>
	{:else}
		<div class="table-scroll">
			<table class="table">
				<thead>
					<tr>
						<th>Topic</th>
						<th>Attempted</th>
						<th>Passed</th>
						<th>Failed</th>
					</tr>
				</thead>
				<tbody>
					{#each progress as row (row.topic)}
						<tr>
							<td>{row.topic}</td>
							<td>{row.attempted}</td>
							<td>{row.passed}</td>
							<td>{row.failed}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	{/if}
</div>
