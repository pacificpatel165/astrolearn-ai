// Batch 10 (Admin document-upload GUI): maps a Document's `status`
// string (PENDING/PROCESSING/READY/FAILED — DocumentStatus, ADR-013
// Decision point 4) to a badge class — same `Record<string,string>`
// lookup + safe fallback pattern `status.ts`'s statusBadgeClass() and
// `answer-source.ts`'s answerSourceBadgeClass() already established for
// their own backend enums.
//
// Colors reused entirely from app.css's existing badge palette, no new
// CSS needed: PENDING/PROCESSING both read as "not done yet" (yellow,
// same `badge-pending` IdentityStatus.PENDING_VERIFICATION already
// uses), READY is the success state (green, `badge-active`), and FAILED
// reuses `badge-locked`'s orange — already this app's established
// "something's wrong here" color (LOCKED identities), even though the
// name itself is Identity-specific.
const DOCUMENT_STATUS_BADGE_CLASSES: Record<string, string> = {
	PENDING: 'badge badge-pending',
	PROCESSING: 'badge badge-pending',
	READY: 'badge badge-active',
	FAILED: 'badge badge-locked'
};

/** Falls back to the plain `.badge` class for any status not in the
 * table above — same defensive reasoning statusBadgeClass() documents. */
export function documentStatusBadgeClass(status: string): string {
	return DOCUMENT_STATUS_BADGE_CLASSES[status] ?? 'badge';
}
