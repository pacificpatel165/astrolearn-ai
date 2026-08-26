<script lang="ts">
	// Batch 08: the GUI counterpart to Batch 07's POST /conversations/ask
	// — a learner types a question, gets back an answer either grounded
	// in ingested content or from the LLM's own general knowledge
	// (ADR-013 point 7), shown with a color-coded `answer_source` badge
	// (Prashant's confirmed design: metadata-only signal, GUI renders
	// the badge — Batch 07's own design discussion).
	//
	// Scrollable transcript, not a single replaced Q&A panel (confirmed
	// via AskUserQuestion over Study's single-panel pattern) — every
	// turn appends to `messages` and `conversationId` is threaded back
	// into each next request so the backend resumes the same
	// Conversation (ADR-012's "multi-turn with stored history").
	//
	// Batch 11 ("Resume conversation", AskUserQuestion): a reload used to
	// start a fresh transcript and a fresh Conversation every time — no
	// GET-conversation-history endpoint existed yet (Batch 08's own
	// comment named this as a known, deferred gap). Now the
	// conversationId persists in localStorage (conversation-storage.ts)
	// and onMount fetches that Conversation's real history back from
	// GET /conversations/{id}/messages, so a reload (or relaunching the
	// browser entirely) picks up where the learner left off.
	import { onMount, tick } from 'svelte';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { answerSourceBadgeClass, answerSourceLabel } from '$lib/answer-source';
	import {
		clearStoredConversationId,
		loadStoredConversationId,
		storeConversationId
	} from '$lib/conversation-storage';

	type AskQuestionResponse = {
		conversation_id: string;
		answer: string;
		answer_source: string;
	};

	type ConversationHistoryResponse = {
		conversation_id: string;
		messages: Array<{
			role: 'learner' | 'assistant';
			content: string;
			answer_source: string | null;
		}>;
	};

	type ChatMessage = {
		id: string;
		role: 'learner' | 'assistant';
		content: string;
		answerSource?: string;
	};

	let messages = $state<ChatMessage[]>([]);
	let conversationId = $state<string | null>(null);
	let questionInput = $state('');
	let sending = $state(false);
	let errorMessage = $state<string | null>(null);
	let loadingHistory = $state(false);

	let transcriptEl: HTMLDivElement | undefined;

	// Scrolls the transcript to its latest message — called after each
	// append rather than reactively on `messages.length`, so it runs
	// once per turn instead of once per intermediate state change
	// (learner message appended, then assistant message appended).
	async function scrollToBottom() {
		await tick();
		transcriptEl?.scrollTo({ top: transcriptEl.scrollHeight, behavior: 'smooth' });
	}

	// Batch 11: fetch a previously-stored conversation's history back
	// from the API on mount. A stored id that no longer resolves — the
	// Conversation row was somehow removed, or (less likely day-to-day)
	// belongs to an identity that's since logged out and a different
	// one logged in on the same browser — is treated as "nothing to
	// resume," not an error: the id is cleared and the transcript just
	// starts empty, same as a learner who never had one. Surfacing a
	// visible error for a stale id the learner never directly acted on
	// would be a worse experience than silently falling back to fresh.
	async function loadHistory() {
		const storedConversationId = loadStoredConversationId();
		if (storedConversationId === null) return;

		loadingHistory = true;

		try {
			const history = await authedFetch<ConversationHistoryResponse>(
				`/conversations/${storedConversationId}/messages`
			);

			conversationId = history.conversation_id;
			messages = history.messages.map((message) => ({
				id: crypto.randomUUID(),
				role: message.role,
				content: message.content,
				answerSource: message.answer_source ?? undefined
			}));
			scrollToBottom();
		} catch {
			clearStoredConversationId();
		} finally {
			loadingHistory = false;
		}
	}

	onMount(() => {
		loadHistory();
	});

	async function askQuestion() {
		const question = questionInput.trim();
		// Also guards against loadHistory()'s own in-flight fetch: without
		// this, a learner typing fast enough on page load could push an
		// optimistic message that loadHistory()'s later `messages = ...`
		// (a full replace, not an append) would then silently clobber.
		if (question === '' || sending || loadingHistory) return;

		messages.push({ id: crypto.randomUUID(), role: 'learner', content: question });
		questionInput = '';
		errorMessage = null;
		sending = true;
		scrollToBottom();

		try {
			const result = await authedFetch<AskQuestionResponse>('/conversations/ask', {
				method: 'POST',
				body: JSON.stringify({ question, conversation_id: conversationId })
			});

			conversationId = result.conversation_id;
			storeConversationId(result.conversation_id);
			messages.push({
				id: crypto.randomUUID(),
				role: 'assistant',
				content: result.answer,
				answerSource: result.answer_source
			});
			scrollToBottom();
		} catch (error) {
			// The learner's own message stays in the transcript on
			// failure — same "keep what the user did, surface the error
			// separately" shape as this app's other forms, rather than
			// silently rolling it back as if it was never sent.
			errorMessage = error instanceof ApiError ? error.message : 'Could not get an answer.';
		} finally {
			sending = false;
		}
	}

	function handleKeydown(event: KeyboardEvent) {
		// Enter sends, Shift+Enter inserts a newline — standard chat-input
		// convention, and the only reason this is a <textarea> instead of
		// a plain <input>: a question is sometimes more than one line.
		if (event.key === 'Enter' && !event.shiftKey) {
			event.preventDefault();
			askQuestion();
		}
	}

	// Batch 09 (Prashant): "close" means leave this screen, not clear the
	// transcript — confirmed via AskUserQuestion. /topics is this app's
	// own established default landing page (Nav.svelte's brand link and
	// the post-login redirect both already treat it that way), so this
	// reuses that same destination rather than inventing a new one.
	//
	// Batch 11 re-confirmed the same call now that there's real
	// persisted state to consider: Close does NOT clear the stored
	// conversationId either, so navigating back to /ask later still
	// resumes this same conversation. Starting a deliberately fresh one
	// has no affordance yet — a "New conversation" action, if wanted,
	// is its own follow-up, not bundled into what Close already means.
	function closeAsk() {
		goto(resolve('/topics'));
	}
</script>

<div class="card stack">
	<div class="row ask-header">
		<h1>Ask a question</h1>
		<button class="btn-close" onclick={closeAsk} aria-label="Close">✕</button>
	</div>
	<p class="muted">
		Ask anything about astronomy. Answers grounded in this app's own content are badged accordingly
		— otherwise you're getting the assistant's general knowledge.
	</p>

	<div class="transcript" bind:this={transcriptEl}>
		{#if loadingHistory}
			<p class="muted transcript__empty">Loading your previous conversation…</p>
		{:else if messages.length === 0}
			<p class="muted transcript__empty">No questions yet — ask your first one below.</p>
		{:else}
			{#each messages as message (message.id)}
				<div class="chat-turn chat-turn--{message.role}">
					{#if message.role === 'assistant' && message.answerSource}
						<span class={answerSourceBadgeClass(message.answerSource)}>
							{answerSourceLabel(message.answerSource)}
						</span>
					{/if}
					<p class="chat-turn__content">{message.content}</p>
				</div>
			{/each}
		{/if}

		{#if sending}
			<p class="muted">Thinking…</p>
		{/if}
	</div>

	{#if errorMessage}
		<p class="alert alert-error" role="alert">{errorMessage}</p>
	{/if}

	<div class="row">
		<textarea
			class="ask-input"
			placeholder="Ask a question about astronomy…"
			rows="2"
			bind:value={questionInput}
			onkeydown={handleKeydown}
			disabled={sending || loadingHistory}></textarea>
		<button
			class="btn"
			disabled={questionInput.trim() === '' || sending || loadingHistory}
			onclick={askQuestion}
		>
			{sending ? 'Sending…' : 'Ask'}
		</button>
	</div>
</div>

<style>
	.ask-header {
		justify-content: space-between;
	}

	.ask-header h1 {
		margin: 0;
	}

	.btn-close {
		font: inherit;
		font-size: 1.1rem;
		line-height: 1;
		padding: var(--space-1) var(--space-2);
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-surface);
		color: var(--color-text-muted);
		cursor: pointer;
	}

	.btn-close:hover {
		border-color: var(--color-primary);
		color: var(--color-text);
	}

	.transcript {
		display: flex;
		flex-direction: column;
		gap: var(--space-3);
		max-height: 26rem;
		overflow-y: auto;
		padding: var(--space-2) 0;
	}

	.transcript__empty {
		margin: 0;
	}

	.chat-turn {
		display: flex;
		flex-direction: column;
		gap: var(--space-1);
		align-items: flex-start;
		max-width: 34rem;
		padding: var(--space-3) var(--space-4);
		border-radius: var(--radius);
	}

	/* Learner turns right-aligned, assistant turns left-aligned — the
	   standard chat-bubble convention, mirrored via margin-left: auto
	   rather than flex-direction: row-reverse on the parent, so the
	   badge (assistant-only) never has to account for a mirrored
	   layout. */
	.chat-turn--learner {
		align-self: flex-end;
		background: rgba(91, 79, 219, 0.08);
		border: 1px solid var(--color-primary);
	}

	.chat-turn--assistant {
		align-self: flex-start;
		background: var(--color-surface);
		border: 1px solid var(--color-border);
	}

	.chat-turn__content {
		margin: 0;
		white-space: pre-wrap;
	}

	.ask-input {
		flex: 1;
		font: inherit;
		resize: vertical;
		padding: var(--space-2) var(--space-3);
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-surface);
		color: var(--color-text);
	}
</style>
