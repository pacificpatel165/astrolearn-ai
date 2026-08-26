<script lang="ts">
	// Batch D: the Admin-facing counterpart to Batch C's `/progress` —
	// "Admin have access to Analytics Domain and see the progress"
	// (Prashant, 2026-08-13). Same no-client-side-role-check convention
	// `/pending` already established (Batch-28's own comment): the server
	// (`require_admin`) is the only place this is actually enforced, so
	// this page just makes the call and reacts to a 403 with an in-page
	// message, rather than guessing at the caller's roles beforehand.
	import { onMount } from 'svelte';
	import { SvelteMap, SvelteSet } from 'svelte/reactivity';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';

	type StudentTopicProgress = {
		learner_id: string;
		student_email: string;
		topic: string;
		attempted: number;
		passed: number;
		failed: number;
	};

	type AllStudentsProgressResponse = { students: StudentTopicProgress[] };

	type StudentGroup = {
		learnerId: string;
		email: string;
		topics: StudentTopicProgress[];
		totalAttempted: number;
		totalPassed: number;
		totalFailed: number;
	};

	let rows = $state<StudentTopicProgress[] | null>(null);
	let errorMessage = $state<string | null>(null);
	let forbidden = $state(false);

	// Prashant's follow-up: group the flat (student, topic) rows by
	// student, collapsed by default, with a +/- toggle per student —
	// the API's own response shape didn't need to change for this, it's
	// a pure client-side regrouping of the same rows the table already
	// rendered flat.
	let expandedStudents = new SvelteSet<string>();

	const groups = $derived.by((): StudentGroup[] => {
		if (rows === null) return [];

		// SvelteSet/SvelteMap, not the built-ins — eslint-plugin-svelte's
		// svelte/prefer-svelte-reactivity rule flags any mutable Map/Set
		// regardless of whether it's actually reactive state (this one is
		// rebuilt fresh inside $derived.by on every recompute, never
		// mutated across renders, so the rule is being conservative here)
		// — cheapest fix is the drop-in swap rather than a suppression.
		const byLearnerId = new SvelteMap<string, StudentGroup>();

		for (const row of rows) {
			let group = byLearnerId.get(row.learner_id);
			if (!group) {
				group = {
					learnerId: row.learner_id,
					email: row.student_email,
					topics: [],
					totalAttempted: 0,
					totalPassed: 0,
					totalFailed: 0
				};
				byLearnerId.set(row.learner_id, group);
			}
			group.topics.push(row);
			group.totalAttempted += row.attempted;
			group.totalPassed += row.passed;
			group.totalFailed += row.failed;
		}

		return [...byLearnerId.values()];
	});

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

		try {
			const result = await authedFetch<AllStudentsProgressResponse>('/analytics/students-progress');
			rows = result.students;
		} catch (error) {
			if (error instanceof ApiError && error.status === 403) {
				forbidden = true;
			} else if (error instanceof ApiError) {
				errorMessage = error.message;
			}
		}
	}

	onMount(loadProgress);
</script>

<div class="card stack">
	<h1>Analytics</h1>
	<p class="muted">
		Every student's quiz results, grouped by topic — accumulated across every attempt they've
		recorded.
	</p>

	{#if forbidden}
		<p class="alert alert-error" role="alert">You don't have access to this page.</p>
	{:else if errorMessage}
		<p class="alert alert-error" role="alert">{errorMessage}</p>
	{:else if rows === null}
		<p>Loading…</p>
	{:else if rows.length === 0}
		<p class="muted">No quiz attempts recorded by any student yet.</p>
	{:else}
		<div class="table-scroll">
			<table class="table">
				<thead>
					<tr>
						<th aria-hidden="true"></th>
						<th>Student</th>
						<th>Topic</th>
						<th>Attempted</th>
						<th>Passed</th>
						<th>Failed</th>
					</tr>
				</thead>
				<tbody>
					{#each groups as group (group.learnerId)}
						{@const isExpanded = expandedStudents.has(group.learnerId)}
						<tr class="analytics-group-row">
							<td>
								<button
									class="analytics-toggle"
									onclick={() => toggleStudent(group.learnerId)}
									aria-expanded={isExpanded}
									aria-label="{isExpanded ? 'Collapse' : 'Expand'} {group.email}"
								>
									{isExpanded ? '−' : '+'}
								</button>
							</td>
							<td>{group.email}</td>
							<td class="muted">
								{group.topics.length}
								{group.topics.length === 1 ? 'topic' : 'topics'}
							</td>
							<td>{group.totalAttempted}</td>
							<td>{group.totalPassed}</td>
							<td>{group.totalFailed}</td>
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
	{/if}
</div>

<style>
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
