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

	// Batch B: replaces Batch-04's "reveal the answer as text" panel with
	// an actual multiple-choice quiz — one question at a time, a Next
	// button, and a progress bar (Prashant's confirmed design over the
	// alternative all-questions-in-a-list layout).
	let quizIndex = $state(0);
	let quizScore = $state(0);
	let selectedOption = $state<string | null>(null);
	let isAnswerSubmitted = $state(false);
	let quizFinished = $state(false);
	// Each question's four options, correct_answer + distractors shuffled
	// together once per question (not on every render — re-shuffling on
	// each render would visibly reorder the buttons out from under the
	// learner's cursor). Built right after a quiz is generated.
	let questionOptions = $state<Record<string, string[]>>({});

	// Submitting the finished attempt to Analytics (Batch B) — separate
	// loading/error state from quiz generation's own, same "each async
	// thing owns its own state" pattern this page already follows.
	let attemptSubmitting = $state(false);
	let attemptErrorMessage = $state<string | null>(null);
	let attemptResult = $state<{ score_percentage: number; passed: boolean } | null>(null);

	const currentQuestion = $derived(
		quiz && quiz.questions.length > 0 ? quiz.questions[quizIndex] : null
	);
	const currentOptions = $derived(
		currentQuestion ? (questionOptions[currentQuestion.id] ?? []) : []
	);
	const isLastQuestion = $derived(quiz !== null && quizIndex === quiz.questions.length - 1);

	function shuffled<T>(items: T[]): T[] {
		const copy = [...items];
		for (let i = copy.length - 1; i > 0; i--) {
			const j = Math.floor(Math.random() * (i + 1));
			[copy[i], copy[j]] = [copy[j], copy[i]];
		}
		return copy;
	}

	async function generateQuiz() {
		if (selectedTopic === null || !isMaxCountValid) return;

		quizErrorMessage = null;
		quiz = null;
		quizSkipped = [];
		quizAvailableCount = null;
		quizIndex = 0;
		quizScore = 0;
		selectedOption = null;
		isAnswerSubmitted = false;
		quizFinished = false;
		questionOptions = {};
		attemptErrorMessage = null;
		attemptResult = null;
		quizGenerating = true;

		try {
			const result = await authedFetch<GenerateQuizResponse>('/assessments/quiz', {
				method: 'POST',
				body: JSON.stringify({ topic: selectedTopic, max_count: maxCount })
			});

			quiz = result.quiz;
			quizSkipped = result.skipped;
			quizAvailableCount = result.available_count;
			questionOptions = Object.fromEntries(
				result.quiz.questions.map((question) => [
					question.id,
					shuffled([question.correct_answer, ...question.distractors])
				])
			);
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

	function selectOption(option: string) {
		if (isAnswerSubmitted) return;
		selectedOption = option;
	}

	function submitAnswer() {
		if (selectedOption === null || isAnswerSubmitted || currentQuestion === null) return;

		isAnswerSubmitted = true;
		if (selectedOption === currentQuestion.correct_answer) {
			quizScore += 1;
		}
	}

	async function nextQuestion() {
		if (!isLastQuestion) {
			quizIndex += 1;
			selectedOption = null;
			isAnswerSubmitted = false;
			return;
		}

		quizFinished = true;

		if (quiz === null) return;

		attemptSubmitting = true;
		attemptErrorMessage = null;

		try {
			attemptResult = await authedFetch<{ score_percentage: number; passed: boolean }>(
				'/analytics/quiz-attempts',
				{
					method: 'POST',
					body: JSON.stringify({
						quiz_id: quiz.id,
						topic: quiz.topic,
						total_questions: quiz.questions.length,
						correct_count: quizScore
					})
				}
			);
		} catch (error) {
			attemptErrorMessage =
				error instanceof ApiError ? error.message : 'Could not save your result.';
		} finally {
			attemptSubmitting = false;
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
	// SvelteSet, not the built-in Set — a plain Set's mutations
	// (.add()/.delete()) aren't tracked by Svelte 5's reactivity system,
	// so toggling membership wouldn't rerender without it.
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

			{#if !quizFinished && currentQuestion}
				<div class="quiz-progress">
					<p class="quiz-progress__label muted">
						Question {quizIndex + 1} of {quiz.questions.length}
					</p>
					<div class="quiz-progress__bar">
						<div
							class="quiz-progress__fill"
							style="width: {Math.round((quizIndex / quiz.questions.length) * 100)}%"
						></div>
					</div>
				</div>

				<div class="question-card">
					<p class="question-card__prompt">{currentQuestion.question}</p>

					<div class="quiz-options" role="radiogroup" aria-label="Answer options">
						{#each currentOptions as option, optionIndex (optionIndex)}
							<button
								class="quiz-option"
								class:quiz-option--selected={selectedOption === option}
								class:quiz-option--correct={isAnswerSubmitted &&
									option === currentQuestion.correct_answer}
								class:quiz-option--incorrect={isAnswerSubmitted &&
									selectedOption === option &&
									option !== currentQuestion.correct_answer}
								disabled={isAnswerSubmitted}
								onclick={() => selectOption(option)}
							>
								{option}
							</button>
						{/each}
					</div>

					{#if !isAnswerSubmitted}
						<button class="btn" disabled={selectedOption === null} onclick={submitAnswer}>
							Submit answer
						</button>
					{:else}
						{#if selectedOption === currentQuestion.correct_answer}
							<p class="alert alert-success" role="status">Correct!</p>
						{:else}
							<p class="alert alert-error" role="status">
								Incorrect — the correct answer is highlighted above.
							</p>
						{/if}
						<button class="btn" onclick={nextQuestion}>
							{isLastQuestion ? 'Finish quiz' : 'Next question'}
						</button>
					{/if}
				</div>
			{:else if quizFinished}
				<div class="quiz-summary">
					<h3>Quiz complete</h3>
					<p>
						Score: {quizScore} / {quiz.questions.length}
						({Math.round((quizScore / quiz.questions.length) * 100)}%)
					</p>

					{#if attemptSubmitting}
						<p class="muted">Saving your result…</p>
					{:else if attemptErrorMessage}
						<p class="alert alert-error" role="alert">{attemptErrorMessage}</p>
					{:else if attemptResult}
						<span class="badge {attemptResult.passed ? 'badge-active' : 'badge-locked'}">
							{attemptResult.passed ? 'Passed' : 'Not passed'}
						</span>
					{/if}
				</div>
			{/if}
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
		font-weight: 600;
	}

	/* Batch B: the "how many correct" progress bar above the current
	   question — a plain filled div, not a <progress> element, so the
	   fill color can match `--color-primary` the rest of the page
	   already uses instead of the browser's native (unthemeable) bar. */
	.quiz-progress {
		display: flex;
		flex-direction: column;
		gap: var(--space-1);
	}

	.quiz-progress__label {
		margin: 0;
		font-size: 0.8125rem;
	}

	.quiz-progress__bar {
		height: 6px;
		border-radius: 999px;
		background: var(--color-border);
		overflow: hidden;
	}

	.quiz-progress__fill {
		height: 100%;
		background: var(--color-primary);
		transition: width 0.2s ease;
	}

	.quiz-options {
		display: flex;
		flex-direction: column;
		gap: var(--space-2);
	}

	.quiz-option {
		font: inherit;
		text-align: left;
		padding: var(--space-3) var(--space-4);
		border: 1px solid var(--color-border);
		border-radius: var(--radius);
		background: var(--color-surface);
		color: var(--color-text);
		cursor: pointer;
		transition:
			background-color 0.12s ease,
			border-color 0.12s ease;
	}

	.quiz-option:hover:not(:disabled) {
		border-color: var(--color-primary);
	}

	.quiz-option:disabled {
		cursor: default;
	}

	.quiz-option--selected {
		border-color: var(--color-primary);
		background: rgba(91, 79, 219, 0.08);
	}

	/* Applied on top of --selected once submitted — a submitted correct
	   pick and the always-revealed correct answer share this class, so a
	   learner who guessed wrong still sees which option was right. */
	.quiz-option--correct {
		border-color: var(--color-success-text);
		background: var(--color-success-bg);
		color: var(--color-success-text);
	}

	.quiz-option--incorrect {
		border-color: var(--color-error-text);
		background: var(--color-error-bg);
		color: var(--color-error-text);
	}

	/* `.alert-success` doesn't exist globally (app.css only has
	   `.alert-error`/`.alert-info`, and `.alert-info` is actually styled
	   green for "skipped X" notices, not "correct!") — scoped here rather
	   than added to app.css for one page's own per-question feedback. */
	.alert-success {
		background: var(--color-success-bg);
		color: var(--color-success-text);
		padding: var(--space-3) var(--space-4);
		border-radius: var(--radius);
		font-size: 0.9375rem;
	}

	.quiz-summary {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		gap: var(--space-2);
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
