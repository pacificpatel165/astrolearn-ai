<script lang="ts">
	// Batch D: the Admin-facing counterpart to Batch C's `/progress` —
	// "Admin have access to Analytics Domain and see the progress"
	// (Prashant, 2026-08-13). Same no-client-side-role-check convention
	// `/pending` already established (Batch-28's own comment): the server
	// (`require_admin`) is the only place this is actually enforced, so
	// this page just makes the call and reacts to a 403 with an in-page
	// message, rather than guessing at the caller's roles beforehand.
	import { onMount } from 'svelte';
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

	let rows = $state<StudentTopicProgress[] | null>(null);
	let errorMessage = $state<string | null>(null);
	let forbidden = $state(false);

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
						<th>Student</th>
						<th>Topic</th>
						<th>Attempted</th>
						<th>Passed</th>
						<th>Failed</th>
					</tr>
				</thead>
				<tbody>
					{#each rows as row (`${row.learner_id}:${row.topic}`)}
						<tr>
							<td>{row.student_email}</td>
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
