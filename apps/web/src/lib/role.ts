// Batch-38b follow-up: mirrors $lib/status.ts's shape, one shared place
// mapping a role name to its color-coded badge class, used by /me and
// /pending so both apply the same colors instead of inventing their own.
const ROLE_BADGE_CLASSES: Record<string, string> = {
	Student: 'badge badge-role-student',
	Admin: 'badge badge-role-admin'
};

/** Falls back to the plain `.badge` class for any role not in the table
 * above (Parent, Teacher today) — not every role needs its own color,
 * only the ones asked for. */
export function roleBadgeClass(role: string): string {
	return ROLE_BADGE_CLASSES[role] ?? 'badge';
}
