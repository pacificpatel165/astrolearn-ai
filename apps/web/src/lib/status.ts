// Batch-38b: one place mapping an Identity's `status` string (the
// values IdentityStatus can hold — ACTIVE, PENDING_VERIFICATION,
// LOCKED, DEACTIVATED) to its color-coded badge class, so /me and the
// admin dashboard (Batch-38d, once it lists identities across every
// status at once) apply the same colors rather than each page inventing
// its own mapping.
const STATUS_BADGE_CLASSES: Record<string, string> = {
	ACTIVE: 'badge badge-active',
	PENDING_VERIFICATION: 'badge badge-pending',
	LOCKED: 'badge badge-locked',
	DEACTIVATED: 'badge badge-deactivated'
};

/** Falls back to the plain `.badge` class for any status not in the
 * table above — defensive, not currently reachable, same reasoning
 * Identity.record_login()'s own fallback branch documents: a future
 * status added to the backend enum shouldn't break this page, just
 * render less colorfully until this table is updated too. */
export function statusBadgeClass(status: string): string {
	return STATUS_BADGE_CLASSES[status] ?? 'badge';
}
