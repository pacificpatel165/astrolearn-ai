// Batch-38a: a single, shared place holding "who is the caller, and
// what are their roles" — introduced specifically so the new Nav
// component can decide what to show (Admin-only links, the caller's own
// email, Log out) without every page independently calling GET /me just
// to answer that question. Before this batch, /me's own page did its
// own authedFetch('/identities/me') call; that's still true (a profile
// page reasonably wants fresh data), but Nav needed the same
// information available *everywhere*, not just on /me — duplicating
// that fetch per-page would mean an extra network round trip on every
// single page load just to render the nav bar.
//
// Same `.svelte.ts` + function-exports-not-raw-`let` pattern
// session.svelte.ts already established (see that file's own comment
// for why) — this is the second piece of shared client-side state in
// the app, not a new pattern.

import { authedFetch } from '$lib/api/authed-client';
import { ApiError } from '$lib/api/client';
import { getToken } from './session.svelte';

export type CurrentIdentity = {
	id: string;
	email: string;
	actor_type: string;
	status: string;
	roles: string[];
	created_at: string;
	display_name: string;
};

let identity = $state<CurrentIdentity | null>(null);
// Distinguishes "haven't finished the first fetch yet" from "fetched,
// and there genuinely is no identity" (logged out, or the fetch
// failed) — both look like `identity === null`, but a page like /me
// needs to tell them apart to show "Loading…" only for the first case.
let loaded = $state(false);

export function getCurrentIdentity(): CurrentIdentity | null {
	return identity;
}

export function isCurrentIdentityLoaded(): boolean {
	return loaded;
}

/**
 * (Re-)fetch the caller's own identity from GET /me and store it here.
 * A no-op if there's no stored token — deliberately does *not* call
 * authedFetch in that case, since authedFetch treats a missing token as
 * a reason to redirect to /login, which is wrong to trigger just from
 * the layout rendering on a public page like /login or /register
 * itself.
 */
export async function refreshCurrentIdentity(): Promise<void> {
	if (getToken() === null) {
		identity = null;
		loaded = true;
		return;
	}

	try {
		identity = await authedFetch<CurrentIdentity>('/identities/me');
	} catch (error) {
		// A dead token: authedFetch already cleared it and redirected to
		// /login by the time this runs. Any other failure just means Nav
		// falls back to its logged-out rendering rather than crashing —
		// acceptable for a nav bar, unlike a page whose entire job is
		// showing identity details.
		if (!(error instanceof ApiError)) {
			throw error;
		}
		identity = null;
	} finally {
		loaded = true;
	}
}

export function clearCurrentIdentity(): void {
	identity = null;
}
