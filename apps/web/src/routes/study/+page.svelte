<script lang="ts">
	// Assessment Batch-04: the learner-facing counterpart to Batch-03's
	// two endpoints — pick a topic (same GET /topics + pill picker /topics
	// already established, Batch-06 Knowledge), then generate a Quiz
	// and/or Flashcards for it. Two independent result panels, not one
	// shared one: a learner might generate both for the same topic, and
	// each has its own loading/error/result state so requesting one never
	// clobbers or blocks the other (same "each async thing owns its own
	// state" pattern /topics already uses for its topic list vs. fact
	// list).
	//
	// No "All topics" option here, unlike /topics' picker — generation is
	// scoped to exactly one topic (GenerateQuiz/GenerateFlashcards both
	// take a single `topic: str`), so there's nothing for "All" to mean.
	// Both Generate buttons stay disabled until a topic is selected.
	import { onMount } from 'svelte';
	import { SvelteSet } from 'svelte/reactivity';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';

	type QuizQuestion = {
		id: string;
		question: string;
		correct_answer: string;
		distractors: string[];
	};

	type Quiz = {
		id: string;
		topic: string;
		questions: QuizQuestion[];
		created_at: string;
	};

	type Flashcard = {
		id: string;
		topic: string;
		front: string;
		back: string;
		source_fact_id: string;
		created_at: string;
	};

	type SkippedFact = {
		fact_id: string;
		content: string;
		reason: string;
	};

	type GenerateQuizResponse = { quiz: Quiz; skipped: SkippedFact[]; available_count: number };
	type GenerateFlashcardsResponse = {
		flashcards: Flashcard[];
		skipped: SkippedFact[];
		available_count: number;
	};

	const SKIP_REASON_LABEL: Record<string, string> = {
		llm_provider_error: 'AI provider unavailable',
		malformed_response: "AI response couldn't be used"
	};

	let topics = $state<string[] | null>(null);
	let topicsErrorMessage = $state<string | null>(null);
	let selectedTopic = $state<string | null>(null);

	// Batch A (Prashant): the student now chooses how many
	// questions/flashcards to generate, instead of Batch-01's uncapped
	// "one per Fact" default. Shared by both Generate buttons, same as
	// `selectedTopic` — one count applies to whichever panel is
	// generated next. Defaults to 5: small enough to be a reasonable
	// single-sitting quiz, without forcing a student to type a number
	// before their first try.
	let maxCount = $state(5);

	const isMaxCountValid = $derived(Number.isInteger(maxCount) && maxCount >= 1);

	async function loadTopics() {
		topicsErrorMessage = null;

		try {
			topics = await authedFetch<string[]>('/topics');
		} catch (error) {
			topicsErrorMessage = error instanceof ApiError ? error.message : 'Could not load topics.';
		}
	}

	onMount(() => {
		loadTopics();
	});

	function selectTopic(topic: string) {
		if (topic === selectedTopic) return;
		selectedTopic = topic;
	}

	// ------------------------------------------------------------------
	// Quiz
	// ------------------------------------------------------------------

	let quizGenerating = $state(false);
	let quizErrorMessage = $state<string | null>(null);
	let quiz = $state<Quiz | null>(null);
	let quizSkipped = $state<SkippedFact[]>([]);
	let quizAvailableCount = $state<number | null>(null);
	// Which question ids currently have their answer revealed — a
	// learner opts into seeing the correct answer/distractors per
	// question, rather than a quiz that gives everything away at once.
	// SvelteSet, not the built-in Set — a plain Set's mutations
	// (.add()/.delete()) aren't tracked by Svelte 5's reactivity system,
	// so toggling membership wouldn't rerender without it (or without
	// reassigning a whole new Set on every toggle, which SvelteSet
	// avoids needing).
	let revealedQuestions = new SvelteSet<string>();

	async function generateQuiz() {
		if (selectedTopic === null || !isMaxCountValid) return;

		quizErrorMessage = null;
		quiz = null;
		quizSkipped = [];
		quizAvailableCount = null;
		revealedQuestions.clear();
		quizGenerating = true;

		try {
			const result = await authedFetch<GenerateQuizResponse>('/assessments/quiz', {
				method: 'POST',
				body: JSON.stringify({ topic: selectedTopic, max_count: maxCount })
			});

			quiz = result.quiz;
			quizSkipped = result.skipped;
			quizAvailableCount = result.available_count;
		} catch (error) {
			// 422 covers both "no Facts in this topic" and "every Fact
			// failed generation" (routers/assessment.py's own docstring) —
			// the API's `detail` message already distinguishes them for
			// the learner, no separate handling needed here.
			quizErrorMessage = error instanceof ApiError ? error.message : 'Could not generate a quiz.';
		} finally {
			quizGenerating = false;
		}
	}

	function toggleReveal(questionId: string) {
		if (revealedQuestions.has(questionId)) {
			revealedQuestions.delete(questionId);
		} else {
			revealedQuestions.add(questionId);
		}
	}

	// ------------------------------------------------------------------
	// Flashcards
	// ------------------------------------------------------------------

	let flashcardsGenerating = $state(false);
	let flashcardsErrorMessage = $state<string | null>(null);
	let flashcards = $state<Flashcard[] | null>(null);
	let flashcardsSkipped = $state<SkippedFact[]>([]);
	let flashcardsAvailableCount = $state<number | null>(null);
	// Which flashcard ids are currently flipped to show their back.
	// SvelteSet — same reactivity reasoning as revealedQuestions above.
	let flippedFlashcards = new SvelteSet<string>();

	async function generateFlashcards() {
		if (selectedTopic === null || !isMaxCountValid) return;

		flashcardsErrorMessage = null;
		flashcards = null;
		flashcardsSkipped = [];
		flashcardsAvailableCount = null;
		flippedFlashcards.clear();
		flashcardsGenerating = true;

		try {
			const result = await authedFetch<GenerateFlashcardsResponse>('/assessments/flashcards', {
				method: 'POST',
				body: JSON.stringify({ topic: selectedTopic, max_count: maxCount })
			});

			flashcards = result.flashcards;
			flashcardsSkipped = result.skipped;
			flashcardsAvailableCount = result.available_count;
		} catch (error) {
			flashcardsErrorMessage =
				error instanceof ApiError ? error.message : 'Could not generate flashcards.';
		} finally {
			flashcardsGenerating = false;
		}
	}

	function toggleFlip(flashcardId: string) {
		if (flippedFlashcards.has(flashcardId)) {
			flippedFlashcards.delete(flashcardId);
		} else {
			flippedFlashcards.add(flashcardId);
		}
	}
</script>

<div class="card stack">
	<h1>Study</h1>
	<p class="muted">Pick a topic, then generate a quiz or flashcards from its Facts.</p>

	{#if topicsErrorMessage}
		<p class="alert alert-error" role="alert">{topicsErrorMessage}</p>
	{:else if topics === null}
		<p>Loading topics…</p>
	{:else if topics.length === 0}
		<p class="muted">No topics yet — check back once some Facts have been added.</p>
	{:else}
		<div class="topic-picker" role="group" aria-label="Choose a topic">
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

	<div class="row">
		<label class="field field--inline">
			<span>How many?</span>
			<input type="number" min="1" step="1" bind:value={maxCount} />
		</label>
		<button
			class="btn"
			disabled={selectedTopic === null || !isMaxCountValid || quizGenerating}
			onclick={generateQuiz}
		>
			{quizGenerating ? 'Generating quiz…' : 'Generate quiz'}
		</button>
		<button
			class="btn btn-secondary"
			disabled={selectedTopic === null || !isMaxCountValid || flashcardsGenerating}
			onclick={generateFlashcards}
		>
			{flashcardsGenerating ? 'Generating flashcards…' : 'Generate flashcards'}
		</button>
	</div>
</div>

{#if quizErrorMessage || quiz}
	<div class="card stack">
		<h2>Quiz{quiz ? `: ${quiz.topic}` : ''}</h2>

		{#if quizErrorMessage}
			<p class="alert alert-error" role="alert">{quizErrorMessage}</p>
		{:else if quiz}
			{#if quizAvailableCount !== null && quizAvailableCount < maxCount}
				<p class="alert alert-info" role="status">
					Only {quizAvailableCount}
					{quizAvailableCount === 1 ? 'fact' : 'facts'} available for this topic — generated as many as
					possible.
				</p>
			{/if}
			{#if quizSkipped.length > 0}
				<p class="alert alert-info" role="status">
					Skipped {quizSkipped.length}
					{quizSkipped.length === 1 ? 'fact' : 'facts'} that couldn't be turned into a question.
				</p>
			{/if}

			<div class="stack">
				{#each quiz.questions as question, index (question.id)}
					<div class="question-card">
						<p class="question-card__prompt"><strong>{index + 1}.</strong> {question.question}</p>

						{#if revealedQuestions.has(question.id)}
							<p class="question-card__answer">
								<span class="badge badge-active">Correct</span>
								{question.correct_answer}
							</p>
							<ul class="question-card__distractors">
								{#each question.distractors as distractor, distractorIndex (distractorIndex)}
									<li>{distractor}</li>
								{/each}
							</ul>
						{/if}

						<button class="btn btn-secondary btn-sm" onclick={() => toggleReveal(question.id)}>
							{revealedQuestions.has(question.id) ? 'Hide answer' : 'Reveal answer'}
						</button>
					</div>
				{/each}
			</div>
		{/if}
	</div>
{/if}

{#if flashcardsErrorMessage || flashcards}
	<div class="card stack">
		<h2>Flashcards{selectedTopic ? `: ${selectedTopic}` : ''}</h2>

		{#if flashcardsErrorMessage}
			<p class="alert alert-error" role="alert">{flashcardsErrorMessage}</p>
		{:else if flashcards}
			{#if flashcardsAvailableCount !== null && flashcardsAvailableCount < maxCount}
				<p class="alert alert-info" role="status">
					Only {flashcardsAvailableCount}
					{flashcardsAvailableCount === 1 ? 'fact' : 'facts'} available for this topic — generated as
					many as possible.
				</p>
			{/if}
			{#if flashcardsSkipped.length > 0}
				<p class="alert alert-info" role="status">
					Skipped {flashcardsSkipped.length}
					{flashcardsSkipped.length === 1 ? 'fact' : 'facts'} that couldn't be turned into a flashcard.
				</p>
			{/if}

			{#if flashcards.length === 0}
				<p class="muted">No flashcards were generated for this topic.</p>
			{:else}
				<div class="flashcard-grid">
					{#each flashcards as flashcard (flashcard.id)}
						<button
							class="flashcard"
							class:flashcard--flipped={flippedFlashcards.has(flashcard.id)}
							onclick={() => toggleFlip(flashcard.id)}
							aria-label="Flip flashcard"
						>
							{flippedFlashcards.has(flashcard.id) ? flashcard.back : flashcard.front}
						</button>
					{/each}
				</div>
			{/if}
		{/if}
	</div>
{/if}

{#if quizSkipped.length > 0 || flashcardsSkipped.length > 0}
	<div class="card stack">
		<h2>Skipped Facts</h2>
		<div class="table-scroll">
			<table class="table">
				<thead>
					<tr>
						<th>Content</th>
						<th>Reason</th>
					</tr>
				</thead>
				<tbody>
					{#each [...quizSkipped, ...flashcardsSkipped] as entry, index (index)}
						<tr>
							<td>{entry.content}</td>
							<td>{SKIP_REASON_LABEL[entry.reason] ?? entry.reason}</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>
	</div>
{/if}

<style>
	/* Batch A: the count input sits inline in the same row as the two
	   Generate buttons, not stacked above a form the way `.field` is
	   normally used elsewhere (e.g. /register) — this override keeps
	   `.field`'s label styling but drops its block-form margin-bottom
	   and narrows the input, since it's one number, not a whole form. */
	.field--inline {
		flex-direction: row;
		align-items: center;
		gap: var(--space-2);
		margin-bottom: 0;
	}

	.field--inline input {
		width: 4.5rem;
	}

	.question-card {
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		padding: var(--space-3) var(--space-4);
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
	}

	.question-card__prompt {
		margin: 0;
	}

	.question-card__answer {
		margin: 0;
		display: flex;
		align-items: center;
		gap: var(--space-2);
	}

	.question-card__distractors {
		margin: 0;
		padding-left: var(--space-5);
		color: var(--color-text-muted);
	}

	.flashcard-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
		gap: var(--space-3);
	}

	.flashcard {
		font: inherit;
		text-align: left;
		min-height: 120px;
		padding: var(--space-4);
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-surface);
		color: var(--color-text);
		cursor: pointer;
		transition:
			background-color 0.12s ease,
			border-color 0.12s ease;
	}

	.flashcard:hover {
		border-color: var(--color-primary);
	}

	.flashcard--flipped {
		background: rgba(91, 79, 219, 0.08);
		border-color: var(--color-primary);
	}
</style>
