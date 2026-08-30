<script lang="ts">
	// Batch D: the Admin-facing counterpart to Batch C's `/progress` —
	// "Admin have access to Analytics Domain and see the progress"
	// (Prashant, 2026-08-13). Same no-client-side-role-check convention
	// `/pending` already established (Batch-28's own comment): the server
	// (`require_admin`) is the only place this is actually enforced, so
	// this page just makes the call and reacts to a 403 with an in-page
	// message, rather than guessing at the caller's roles beforehand.
	//
	// Session 3, Batch 14: the API now does the (student, topic) grouping
	// and pages by student — this page's own client-side `SvelteMap`
	// regrouping (Prashant's earlier follow-up) is gone, since the server
	// response already arrives grouped. Filter/sort/page state lives here
	// and is sent as query params on every (re)load; expand/collapse is
	// still purely client-side (`expandedStudents`), since that's about
	// how a page's own rows are *displayed*, not which rows are fetched.
	//
	// Session 3, Batch 15: a pass-rate-per-topic bar chart, backed by the
	// new unpaginated GET /analytics/topic-pass-rates (confirmed via
	// AskUserQuestion as the most actionable single visual for an Admin —
	// "which topics are students struggling with?"). Chart.js is this
	// project's first charting dependency (also confirmed via
	// AskUserQuestion, over hand-rolled SVG/CSS bars) — it owns the
	// <canvas> imperatively, so it's wired with $effect + onDestroy
	// rather than templated like the rest of this page.
	import { onDestroy, onMount } from 'svelte';
	import { SvelteSet, SvelteURLSearchParams } from 'svelte/reactivity';
	import { Chart, registerables } from 'chart.js';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';

	Chart.register(...registerables);

	type StudentTopicRollup = {
		topic: string;
		attempted: number;
		passed: number;
		failed: number;
	};

	type StudentProgressGroup = {
		learner_id: string;
		student_email: string;
		topics: StudentTopicRollup[];
		total_attempted: number;
		total_passed: number;
		total_failed: number;
	};

	type AllStudentsProgressResponse = {
		students: StudentProgressGroup[];
		page: number;
		page_size: number;
		total_items: number;
		total_pages: number;
	};

	type SortField = 'student_email' | 'total_attempted' | 'total_passed' | 'total_failed';

	type TopicPassRate = {
		topic: string;
		attempted: number;
		passed: number;
		failed: number;
		pass_rate: number;
	};

	type TopicPassRatesResponse = { topics: TopicPassRate[] };

	const PAGE_SIZE = 20;

	let groups = $state<StudentProgressGroup[] | null>(null);
	let page = $state(1);
	let totalPages = $state(0);
	let totalItems = $state(0);
	let topicFilter = $state('');
	let studentEmailFilter = $state('');
	let sortBy = $state<SortField>('student_email');
	let sortDir = $state<'asc' | 'desc'>('asc');
	let errorMessage = $state<string | null>(null);
	let forbidden = $state(false);

	let topicPassRates = $state<TopicPassRate[] | null>(null);
	let chartErrorMessage = $state<string | null>(null);
	let chartCanvas = $state<HTMLCanvasElement | null>(null);
	let chartInstance: Chart | null = null;

	let expandedStudents = new SvelteSet<string>();

	function toggleStudent(learnerId: string) {
		if (expandedStudents.has(learnerId)) {
			expandedStudents.delete(learnerId);
		} else {
			expandedStudents.add(learnerId);
		}
	}

	async function loadProgress() {
		errorMessage = null;
		forbidden = false;

		// SvelteURLSearchParams, not the built-in URLSearchParams —
		// eslint-plugin-svelte's svelte/prefer-svelte-reactivity rule flags
		// any mutable URLSearchParams regardless of whether it's actually
		// reactive state (this one is rebuilt fresh inside loadProgress on
		// every call, never mutated across renders, so the rule is being
		// conservative here) — cheapest fix is the drop-in swap, same
		// reasoning the old SvelteMap/SvelteSet swap in this file's own
		// Batch D history already used.
		const params = new SvelteURLSearchParams({
			page: String(page),
			page_size: String(PAGE_SIZE),
			sort_by: sortBy,
			sort_dir: sortDir
		});
		if (topicFilter.trim() !== '') params.set('topic', topicFilter.trim());
		if (studentEmailFilter.trim() !== '') params.set('student_email', studentEmailFilter.trim());

		try {
			const result = await authedFetch<AllStudentsProgressResponse>(
				`/analytics/students-progress?${params.toString()}`
			);
			groups = result.students;
			totalPages = result.total_pages;
			totalItems = result.total_items;
		} catch (error) {
			if (error instanceof ApiError && error.status === 403) {
				forbidden = true;
			} else if (error instanceof ApiError) {
				errorMessage = error.message;
			}
		}
	}

	function applyFilters() {
		page = 1;
		loadProgress();
	}

	function changeSort(field: SortField) {
		if (sortBy === field) {
			sortDir = sortDir === 'asc' ? 'desc' : 'asc';
		} else {
			sortBy = field;
			sortDir = 'asc';
		}
		page = 1;
		loadProgress();
	}

	function goToPage(nextPage: number) {
		if (nextPage < 1 || nextPage > totalPages) return;
		page = nextPage;
		loadProgress();
	}

	async function loadTopicPassRates() {
		chartErrorMessage = null;

		try {
			const result = await authedFetch<TopicPassRatesResponse>('/analytics/topic-pass-rates');
			topicPassRates = result.topics;
		} catch (error) {
			// A 403 here is redundant with the table's own — both endpoints
			// are require_admin, so if one 403s, so does the other. The
			// table's `forbidden` state already covers the page-level
			// message; this just quietly leaves the chart unrendered.
			if (error instanceof ApiError && error.status !== 403) {
				chartErrorMessage = error.message;
			}
		}
	}

	// Chart.js owns the <canvas> imperatively (it isn't a Svelte
	// component), so it's built/rebuilt here rather than in the template.
	// Re-runs whenever the canvas first mounts or the data changes;
	// destroying the previous instance first avoids leaking one Chart.js
	// instance per re-render.
	$effect(() => {
		if (chartCanvas === null || topicPassRates === null) return;

		chartInstance?.destroy();
		chartInstance = new Chart(chartCanvas, {
			type: 'bar',
			data: {
				labels: topicPassRates.map((row) => row.topic),
				datasets: [
					{
						label: 'Pass rate (%)',
						data: topicPassRates.map((row) => row.pass_rate),
						backgroundColor: 'rgba(59, 130, 246, 0.6)'
					}
				]
			},
			options: {
				responsive: true,
				maintainAspectRatio: false,
				scales: {
					y: {
						beginAtZero: true,
						max: 100,
						ticks: { callback: (value: number | string) => `${value}%` }
					}
				},
				plugins: { legend: { display: false } }
			}
		});
	});

	onDestroy(() => {
		chartInstance?.destroy();
	});

	onMount(() => {
		loadProgress();
		loadTopicPassRates();
	});
</script>

<div class="card stack">
	<h1>Analytics</h1>
	<p class="muted">
		Every student's quiz results, grouped by topic — accumulated across every attempt they've
		recorded.
	</p>

	{#if !forbidden}
		{#if chartErrorMessage}
			<p class="alert alert-error" role="alert">{chartErrorMessage}</p>
		{:else if topicPassRates === null}
			<p>Loading chart…</p>
		{:else if topicPassRates.length === 0}
			<p class="muted">
				No quiz attempts recorded yet — the chart will appear once there are some.
			</p>
		{:else}
			<div class="analytics-chart" role="img" aria-label="Pass rate per topic, by topic">
				<canvas bind:this={chartCanvas}></canvas>
			</div>
		{/if}
	{/if}

	<div class="analytics-filters">
		<div class="field">
			<label for="topic-filter">Topic</label>
			<input
				id="topic-filter"
				type="text"
				bind:value={topicFilter}
				placeholder="e.g. Mars"
				onkeydown={(event) => event.key === 'Enter' && applyFilters()}
			/>
		</div>
		<div class="field">
			<label for="student-email-filter">Student email contains</label>
			<input
				id="student-email-filter"
				type="text"
				bind:value={studentEmailFilter}
				placeholder="e.g. prashant"
				onkeydown={(event) => event.key === 'Enter' && applyFilters()}
			/>
		</div>
		<button class="btn btn-secondary btn-sm" onclick={applyFilters}>Apply filters</button>
	</div>

	{#if forbidden}
		<p class="alert alert-error" role="alert">You don't have access to this page.</p>
	{:else if errorMessage}
		<p class="alert alert-error" role="alert">{errorMessage}</p>
	{:else if groups === null}
		<p>Loading…</p>
	{:else if groups.length === 0}
		<p class="muted">No students match the current filters.</p>
	{:else}
		<div class="table-scroll">
			<table class="table">
				<thead>
					<tr>
						<th aria-hidden="true"></th>
						<th>
							<button class="analytics-sort" onclick={() => changeSort('student_email')}>
								Student {sortBy === 'student_email' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
							</button>
						</th>
						<th>Topic</th>
						<th>
							<button class="analytics-sort" onclick={() => changeSort('total_attempted')}>
								Attempted {sortBy === 'total_attempted' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
							</button>
						</th>
						<th>
							<button class="analytics-sort" onclick={() => changeSort('total_passed')}>
								Passed {sortBy === 'total_passed' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
							</button>
						</th>
						<th>
							<button class="analytics-sort" onclick={() => changeSort('total_failed')}>
								Failed {sortBy === 'total_failed' ? (sortDir === 'asc' ? '▲' : '▼') : ''}
							</button>
						</th>
					</tr>
				</thead>
				<tbody>
					{#each groups as group (group.learner_id)}
						{@const isExpanded = expandedStudents.has(group.learner_id)}
						<tr class="analytics-group-row">
							<td>
								<button
									class="analytics-toggle"
									onclick={() => toggleStudent(group.learner_id)}
									aria-expanded={isExpanded}
									aria-label="{isExpanded ? 'Collapse' : 'Expand'} {group.student_email}"
								>
									{isExpanded ? '−' : '+'}
								</button>
							</td>
							<td>{group.student_email}</td>
							<td class="muted">
								{group.topics.length}
								{group.topics.length === 1 ? 'topic' : 'topics'}
							</td>
							<td>{group.total_attempted}</td>
							<td>{group.total_passed}</td>
							<td>{group.total_failed}</td>
						</tr>
						{#if isExpanded}
							{#each group.topics as row (row.topic)}
								<tr class="analytics-topic-row">
									<td aria-hidden="true"></td>
									<td aria-hidden="true"></td>
									<td class="muted">{row.topic}</td>
									<td>{row.attempted}</td>
									<td>{row.passed}</td>
									<td>{row.failed}</td>
								</tr>
							{/each}
						{/if}
					{/each}
				</tbody>
			</table>
		</div>

		<div class="analytics-pagination">
			<button
				class="btn btn-secondary btn-sm"
				disabled={page <= 1}
				onclick={() => goToPage(page - 1)}
			>
				Previous
			</button>
			<span class="muted">
				Page {page} of {totalPages} ({totalItems}
				{totalItems === 1 ? 'student' : 'students'})
			</span>
			<button
				class="btn btn-secondary btn-sm"
				disabled={page >= totalPages}
				onclick={() => goToPage(page + 1)}
			>
				Next
			</button>
		</div>
	{/if}
</div>

<style>
	/* Chart.js needs a bounded, non-canvas-sized parent to size itself
	   against (responsive: true alone isn't enough — an unconstrained
	   canvas grows every time Chart.js redraws it). */
	.analytics-chart {
		position: relative;
		height: 16rem;
	}

	.analytics-filters {
		display: flex;
		flex-wrap: wrap;
		align-items: end;
		gap: var(--space-4);
	}

	.analytics-filters .field {
		min-width: 12rem;
	}

	.analytics-sort {
		font: inherit;
		font-weight: 600;
		background: none;
		border: none;
		padding: 0;
		cursor: pointer;
		color: inherit;
	}

	.analytics-sort:hover {
		color: var(--color-primary);
	}

	.analytics-pagination {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: var(--space-4);
	}

	/* One toggle button per student row — square, monospace +/- glyph so
	   it doesn't jump width when the label flips between the two. */
	.analytics-toggle {
		width: 1.5rem;
		height: 1.5rem;
		display: inline-flex;
		align-items: center;
		justify-content: center;
		font: inherit;
		font-weight: 700;
		line-height: 1;
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-surface);
		color: var(--color-text);
		cursor: pointer;
	}

	.analytics-toggle:hover {
		border-color: var(--color-primary);
		color: var(--color-primary);
	}

	.analytics-group-row td {
		font-weight: 600;
	}

	.analytics-group-row td.muted {
		font-weight: 400;
	}

	/* Indented, lighter-weight sub-rows — visually subordinate to the
	   student row they belong to, without needing a nested <table>. */
	.analytics-topic-row td:nth-child(3) {
		padding-left: var(--space-5);
	}
</style>
