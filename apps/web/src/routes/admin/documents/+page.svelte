<script lang="ts">
	// Batch 10: the missing front door onto Vertical B's real pipeline —
	// POST /documents (Batch-03) already stores the raw file and enqueues
	// Celery's ProcessDocument (extraction → chunking → embedding →
	// Qdrant indexing, Batches 04-05), but nothing in the GUI could reach
	// it until now. No client-side role check gates rendering — same
	// "no route guard" pattern /facts and /admin already establish; the
	// API's own 403 (GET /documents, POST /documents both Admin-only) is
	// what actually enforces this.
	//
	// Manual "Refresh" button, not auto-polling — confirmed via
	// AskUserQuestion: processing happens asynchronously in a Celery
	// worker with no push channel back to the browser, so *something*
	// has to re-fetch to see a status change either way; a button is
	// simpler than an interval timer + cleanup-on-unmount for what's
	// still a teaching project's own admin screen, not a production
	// monitoring dashboard.
	import { onMount } from 'svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { documentStatusBadgeClass } from '$lib/document-status';

	type DocumentRow = {
		id: string;
		source_format: string;
		status: string;
		title: string | null;
		original_filename: string | null;
		error_message: string | null;
		created_at: string;
	};

	let documents = $state<DocumentRow[] | null>(null);
	let loadErrorMessage = $state<string | null>(null);
	let forbidden = $state(false);
	let loading = $state(false);

	let uploadErrorMessage = $state<string | null>(null);
	let uploading = $state(false);
	// Bound to the file input, same reasoning /facts' bulk-import input
	// resets its own — without this, re-selecting the exact same file
	// twice in a row wouldn't fire a second `change` event.
	let uploadFileInput = $state<HTMLInputElement | null>(null);

	// Batch 10b (Prashant, live-testing Batch 10): an Admin who can
	// upload must also be able to remove one — especially a PENDING
	// document stuck because processing never started. Same shared
	// "which row is mid-request" pattern /admin's own identity table
	// uses — a row can only ever be doing one action at a time, and no
	// other row's Delete button should disable while this one is
	// working.
	let deleteErrorMessage = $state<string | null>(null);
	let busyId = $state<string | null>(null);

	async function loadDocuments() {
		loadErrorMessage = null;
		forbidden = false;
		loading = true;

		try {
			documents = await authedFetch<DocumentRow[]>('/documents');
		} catch (error) {
			if (error instanceof ApiError && error.status === 403) {
				forbidden = true;
			} else {
				loadErrorMessage = error instanceof ApiError ? error.message : 'Could not load documents.';
			}
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadDocuments();
	});

	async function handleUpload(event: Event) {
		const input = event.target as HTMLInputElement;
		const file = input.files?.[0];

		if (!file) return;

		uploadErrorMessage = null;
		uploading = true;

		try {
			const formData = new FormData();
			formData.append('file', file);

			const created = await authedFetch<DocumentRow>('/documents', {
				method: 'POST',
				body: formData
			});

			// Prepend rather than re-fetching the whole list — same
			// reasoning /facts' single-add form gives: the response
			// already has the full projection, no round-trip needed.
			// Its status will still read PENDING here; Refresh is how an
			// Admin sees it move to PROCESSING/READY/FAILED.
			documents = [created, ...(documents ?? [])];
		} catch (error) {
			uploadErrorMessage =
				error instanceof ApiError ? error.message : 'Could not upload that document.';
		} finally {
			uploading = false;
			if (uploadFileInput) uploadFileInput.value = '';
		}
	}

	async function handleDelete(id: string, label: string) {
		if (
			!confirm(
				`Permanently delete "${label}"? This also removes its indexed content and cannot be undone.`
			)
		) {
			return;
		}

		deleteErrorMessage = null;
		busyId = id;

		try {
			await authedFetch(`/documents/${id}`, { method: 'DELETE' });
			documents = (documents ?? []).filter((document) => document.id !== id);
		} catch (error) {
			deleteErrorMessage =
				error instanceof ApiError ? error.message : 'Could not delete that document.';
		} finally {
			busyId = null;
		}
	}
</script>

<div class="card stack">
	<h1>Documents</h1>
	<p class="muted">
		Upload a text, PDF, or HTML file to extract, chunk, embed, and index into the knowledge base.
		Processing runs in the background — use Refresh to see status updates.
	</p>

	<div class="field">
		<label for="document-upload">Upload a file</label>
		<input
			id="document-upload"
			type="file"
			accept=".txt,.pdf,.html,.htm,text/plain,application/pdf,text/html"
			disabled={uploading}
			bind:this={uploadFileInput}
			onchange={handleUpload}
		/>
	</div>

	{#if uploading}
		<p class="muted">Uploading…</p>
	{/if}

	{#if uploadErrorMessage}
		<p class="alert alert-error" role="alert">{uploadErrorMessage}</p>
	{/if}

	<hr />

	<div class="row">
		<button class="btn btn-secondary btn-sm" onclick={loadDocuments} disabled={loading}>
			{loading ? 'Refreshing…' : 'Refresh'}
		</button>
	</div>

	{#if forbidden}
		<p class="alert alert-error" role="alert">
			You don't have permission to view this page. Admin access required.
		</p>
	{:else if loadErrorMessage}
		<p class="alert alert-error" role="alert">{loadErrorMessage}</p>
	{:else if documents === null}
		<p>Loading…</p>
	{:else}
		{#if deleteErrorMessage}
			<p class="alert alert-error" role="alert">{deleteErrorMessage}</p>
		{/if}

		{#if documents.length === 0}
			<p class="muted">No documents uploaded yet.</p>
		{:else}
			<div class="table-scroll">
				<table class="table">
					<thead>
						<tr>
							<th>Title</th>
							<th>Format</th>
							<th>Status</th>
							<th>Uploaded</th>
							<th></th>
						</tr>
					</thead>
					<tbody>
						{#each documents as document (document.id)}
							<tr>
								<td>{document.title ?? document.original_filename ?? document.id}</td>
								<td>{document.source_format}</td>
								<td>
									<span class={documentStatusBadgeClass(document.status)}>{document.status}</span>
									{#if document.status === 'FAILED' && document.error_message}
										<p class="muted document-error">{document.error_message}</p>
									{/if}
								</td>
								<td>{new Date(document.created_at).toLocaleString()}</td>
								<td>
									<button
										class="btn btn-danger btn-sm"
										onclick={() =>
											handleDelete(
												document.id,
												document.title ?? document.original_filename ?? document.id
											)}
										disabled={busyId === document.id}
									>
										{busyId === document.id ? 'Deleting…' : 'Delete'}
									</button>
								</td>
							</tr>
						{/each}
					</tbody>
				</table>
			</div>
		{/if}
	{/if}
</div>

<style>
	.document-error {
		margin: var(--space-1) 0 0;
		font-size: 0.8125rem;
	}
</style>
