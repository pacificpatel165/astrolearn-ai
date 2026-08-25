// Batch 08 (GUI chat screen): maps an AskQuestion response's
// `answer_source` string (`"fact"` / `"chunk"` / `"general_knowledge"`,
// see apps/api/schemas/conversation.py's AskQuestionResponseSchema
// docstring) to a badge class and a short learner-facing label — same
// "Record<string,string> lookup table + safe fallback" pattern
// status.ts's statusBadgeClass() already established for a different
// backend enum, reused here rather than inventing a new shape.
//
// Colors borrowed from app.css's existing badge palette rather than
// adding new ones: fact/chunk both mean "grounded in your ingested
// content" (green, like badge-active), general_knowledge means "not
// from your content — ordinary LLM knowledge" (yellow, like
// badge-pending, chosen for the same "worth a second look" connotation
// pending statuses already carry, not because anything is actually
// pending here).

const ANSWER_SOURCE_BADGE_CLASSES: Record<string, string> = {
	fact: 'badge badge-active',
	chunk: 'badge badge-role-admin',
	general_knowledge: 'badge badge-pending'
};

const ANSWER_SOURCE_LABELS: Record<string, string> = {
	fact: 'From a Fact',
	chunk: 'From a document',
	general_knowledge: 'General knowledge'
};

/** Falls back to the plain `.badge` class for any source not in the
 * table above — same defensive reasoning statusBadgeClass() documents:
 * a future AnswerSource value shouldn't break this page, just render
 * less colorfully until this table is updated too. */
export function answerSourceBadgeClass(answerSource: string): string {
	return ANSWER_SOURCE_BADGE_CLASSES[answerSource] ?? 'badge';
}

/** Falls back to the raw value for any source not in the table above,
 * same reasoning as answerSourceBadgeClass(). */
export function answerSourceLabel(answerSource: string): string {
	return ANSWER_SOURCE_LABELS[answerSource] ?? answerSource;
}
