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
	//
	// Batch-07: bulk import, added because one-Fact-at-a-time through the
	// form below doesn't scale to actually populating a knowledge base
	// (Prashant's own call). The file is parsed client-side
	// (`file.text()` + `JSON.parse()`) and POSTed as a plain array — no
	// multipart/file-upload handling needed on the backend, since it's
	// just JSON. Best-effort (POST /facts/bulk's own design): the
	// response always comes back 200 with a `created`/`skipped` summary,
	// never a single all-or-nothing failure for the whole file.
	import { onMount } from 'svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';

	type Fact = {
		id: string;
		content: string;
		topic: string;
		created_at: string;
	};

	type SkippedFactEntry = {
		content: string;
		topic: string;
		reason: string;
	};

	type ImportFactsResponse = {
		created: Fact[];
		skipped: SkippedFactEntry[];
	};

	let facts = $state<Fact[] | null>(null);
	let loadErrorMessage = $state<string | null>(null);

	let content = $state('');
	let topic = $state('');
	let addErrorMessage = $state<string | null>(null);
	let submitting = $state(false);

	let importErrorMessage = $state<string | null>(null);
	let importSummary = $state<ImportFactsResponse | null>(null);
	let importing = $state(false);
	// Bound to the file input's own element, purely so its value can be
	// reset after a successful import — without this, selecting the
	// exact same file twice in a row wouldn't fire a second `change`
	// event, and the second import would silently do nothing.
	let importFileInput = $state<HTMLInputElement | null>(null);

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

	const SKIP_REASON_LABEL: Record<string, string> = {
		invalid_content: 'Invalid content',
		invalid_topic: 'Invalid topic',
		duplicate: 'Duplicate'
	};

	async function handleImportFile(event: Event) {
		const input = event.target as HTMLInputElement;
		const file = input.files?.[0];

		if (!file) return;

		importErrorMessage = null;
		importSummary = null;
		importing = true;

		try {
			const text = await file.text();
			let entries: unknown;

			try {
				entries = JSON.parse(text);
			} catch {
				throw new Error('That file is not valid JSON.');
			}

			if (!Array.isArray(entries)) {
				throw new Error('Expected a JSON array of {content, topic} entries.');
			}

			const result = await authedFetch<ImportFactsResponse>('/facts/bulk', {
				method: 'POST',
				body: JSON.stringify(entries)
			});

			importSummary = result;
			// Prepend the newly created Facts — same reasoning as the
			// single-Fact form above: the response already has the full
			// Fact objects, no reason to re-fetch the whole list.
			facts = [...result.created, ...(facts ?? [])];
		} catch (error) {
			importErrorMessage =
				error instanceof ApiError
					? error.message
					: error instanceof Error
						? error.message
						: 'Could not import that file.';
		} finally {
			importing = false;
			// Reset so re-selecting the same file re-fires `change`.
			if (importFileInput) importFileInput.value = '';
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

	<div class="stack">
		<div>
			<h2>Bulk import</h2>
			<p class="muted">
				Upload a JSON file of <code>&#123;"content", "topic"&#125;</code> entries. Invalid or duplicate
				entries are skipped individually and reported below — the rest of the file still imports.
			</p>
		</div>

		<div class="field">
			<label for="fact-import-file">JSON file</label>
			<input
				id="fact-import-file"
				type="file"
				accept="application/json,.json"
				disabled={importing}
				bind:this={importFileInput}
				onchange={handleImportFile}
			/>
		</div>

		{#if importing}
			<p class="muted">Importing…</p>
		{/if}

		{#if importErrorMessage}
			<p class="alert alert-error" role="alert">{importErrorMessage}</p>
		{/if}

		{#if importSummary}
			<p class="alert alert-info" role="status">
				Imported {importSummary.created.length}
				{importSummary.created.length === 1 ? 'fact' : 'facts'}.
				{#if importSummary.skipped.length > 0}
					Skipped {importSummary.skipped.length}.
				{/if}
			</p>

			{#if importSummary.skipped.length > 0}
				<div class="table-scroll">
					<table class="table">
						<thead>
							<tr>
								<th>Content</th>
								<th>Topic</th>
								<th>Reason</th>
							</tr>
						</thead>
						<tbody>
							{#each importSummary.skipped as entry, index (index)}
								<tr>
									<td>{entry.content}</td>
									<td>{entry.topic}</td>
									<td>{SKIP_REASON_LABEL[entry.reason] ?? entry.reason}</td>
								</tr>
							{/each}
						</tbody>
					</table>
				</div>
			{/if}
		{/if}
	</div>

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
