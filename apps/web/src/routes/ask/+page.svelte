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
	//
	// Batch 12 ("Promote-to-Fact workflow", ADR-011 point 5, AskUserQuestion):
	// an Admin (and only an Admin — `getCurrentIdentity()`'s own roles,
	// same check Nav.svelte's Admin-only group already uses) sees a
	// "Promote to Fact" button on any eligible assistant answer —
	// eligible meaning not already sourced from a Fact, since that
	// content is already curated. Clicking it opens an inline,
	// pre-filled editable form rather than promoting the raw text
	// as-is: FactContent's 500-character cap is tighter than
	// MessageContent's 5000-character one, so a conversational chat
	// answer frequently needs trimming to fit. `promotedMessageIds` is
	// client-side-only, cleared on reload — confirmed via
	// AskUserQuestion: no backend tracking for this first slice, so
	// this only prevents an accidental double-click in the same
	// viewing session, not a genuine re-promotion after a reload.
	import { onMount, tick } from 'svelte';
	import { SvelteSet } from 'svelte/reactivity';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { answerSourceBadgeClass, answerSourceLabel } from '$lib/answer-source';
	import { getCurrentIdentity } from '$lib/auth/current-identity.svelte';
	import {
		clearStoredConversationId,
		loadStoredConversationId,
		storeConversationId
	} from '$lib/conversation-storage';

	type AskQuestionResponse = {
		conversation_id: string;
		answer: string;
		answer_source: string;
		message_id: string;
	};

	type ConversationHistoryResponse = {
		conversation_id: string;
		messages: Array<{
			id: string;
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
		// The real backend Message id — always present for a message
		// loaded from history, only present for an assistant message
		// returned live from askQuestion() (AskQuestionResponseSchema
		// doesn't carry the learner message's own id — see that
		// schema's own docstring). `id` above stays a purely
		// client-side Svelte keying value, unrelated to this.
		messageId?: string;
	};

	// Same `$derived(getCurrentIdentity())` pattern Nav.svelte's own
	// Admin-only group already uses, rather than calling
	// `getCurrentIdentity()` directly inside the `{#each}` block below.
	const currentIdentity = $derived(getCurrentIdentity());

	let messages = $state<ChatMessage[]>([]);
	let conversationId = $state<string | null>(null);
	let questionInput = $state('');
	let sending = $state(false);
	let errorMessage = $state<string | null>(null);
	let loadingHistory = $state(false);

	let promotingMessageId = $state<string | null>(null);
	let promoteTopic = $state('');
	let promoteContent = $state('');
	let promoting = $state(false);
	let promoteError = $state<string | null>(null);
	let promotedMessageIds = new SvelteSet<string>();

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
				answerSource: message.answer_source ?? undefined,
				messageId: message.id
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
				answerSource: result.answer_source,
				messageId: result.message_id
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

	// Batch 12: an assistant answer is eligible to promote when it isn't
	// already sourced from an existing Fact (promoting it again would
	// just create a duplicate — same rule the backend's own
	// PromoteMessageToFact enforces authoritatively; this is only a
	// client-side hint for whether to show the button at all) and
	// hasn't already been promoted in this viewing session.
	function isPromotable(message: ChatMessage): boolean {
		return (
			message.role === 'assistant' &&
			message.messageId !== undefined &&
			message.answerSource !== 'fact' &&
			!promotedMessageIds.has(message.messageId)
		);
	}

	function openPromoteForm(message: ChatMessage) {
		if (message.messageId === undefined) return;
		promotingMessageId = message.messageId;
		promoteContent = message.content;
		promoteTopic = '';
		promoteError = null;
	}

	function cancelPromoteForm() {
		promotingMessageId = null;
	}

	async function submitPromote() {
		const messageId = promotingMessageId;
		const content = promoteContent.trim();
		const topic = promoteTopic.trim();
		if (messageId === null || content === '' || topic === '' || promoting) return;

		promoting = true;
		promoteError = null;

		try {
			await authedFetch(`/messages/${messageId}/promote`, {
				method: 'POST',
				body: JSON.stringify({ content, topic })
			});

			promotedMessageIds.add(messageId);
			promotingMessageId = null;
		} catch (error) {
			promoteError = error instanceof ApiError ? error.message : 'Could not promote this answer.';
		} finally {
			promoting = false;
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

					{#if currentIdentity?.roles.includes('Admin') && message.messageId !== undefined}
						{#if message.messageId !== undefined && promotedMessageIds.has(message.messageId)}
							<p class="muted promote-status">Promoted to Fact ✓</p>
						{:else if isPromotable(message)}
							<button class="btn-link" onclick={() => openPromoteForm(message)}>
								Promote to Fact
							</button>
						{/if}

						{#if promotingMessageId === message.messageId}
							<div class="promote-form">
								<label>
									Topic
									<input type="text" bind:value={promoteTopic} placeholder="e.g. Mars" />
								</label>
								<label>
									Fact content
									<textarea rows="3" bind:value={promoteContent}></textarea>
								</label>

								{#if promoteError}
									<p class="alert alert-error" role="alert">{promoteError}</p>
								{/if}

								<div class="row promote-form__actions">
									<button
										class="btn btn-sm"
										disabled={promoteTopic.trim() === '' ||
											promoteContent.trim() === '' ||
											promoting}
										onclick={submitPromote}
									>
										{promoting ? 'Saving…' : 'Save as Fact'}
									</button>
									<button
										class="btn btn-secondary btn-sm"
										disabled={promoting}
										onclick={cancelPromoteForm}
									>
										Cancel
									</button>
								</div>
							</div>
						{/if}
					{/if}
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

	/* Batch 12: this page's own first text-link-styled button — no
	   existing shared `.btn-link` class in app.css to reuse, so scoped
	   here rather than adding a new global class for a single caller. */
	.btn-link {
		align-self: flex-start;
		font: inherit;
		padding: 0;
		border: none;
		background: none;
		color: var(--color-primary);
		text-decoration: underline;
		cursor: pointer;
	}

	.promote-status {
		margin: 0;
		font-size: 0.8125rem;
	}

	.promote-form {
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
		width: 100%;
		padding: var(--space-3);
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-bg);
	}

	.promote-form label {
		display: flex;
		flex-direction: column;
		gap: var(--space-1);
		font-size: 0.8125rem;
		color: var(--color-text-muted);
	}

	.promote-form input,
	.promote-form textarea {
		font: inherit;
		padding: var(--space-2);
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-surface);
		color: var(--color-text);
		resize: vertical;
	}

	.promote-form__actions {
		justify-content: flex-start;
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
