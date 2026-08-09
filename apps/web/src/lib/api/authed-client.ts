// Batch-28: every protected page needs the same three things — attach
// the stored bearer token, and if the API comes back with a 401, treat
// the token as dead (clear it, send the caller to /login). Batch-27's
// /me page had this inline since it was the only page that needed it;
// this page (the Admin pending-approval queue) is the second, so it's
// extracted here rather than copy-pasted — /me itself is refactored to
// use this too, so there's exactly one place this logic lives.
//
// Deliberately layered *on top of* apiFetch, not merged into it:
// apiFetch stays usable for unauthenticated calls (register, login
// itself) that must never accidentally attach a stale token or trigger
// a redirect loop.

import { goto } from '$app/navigation';
import { resolve } from '$app/paths';
import { apiFetch, ApiError } from './client';
import { clearToken, getToken } from '$lib/auth/session.svelte';

/**
 * Like `apiFetch`, but requires a stored token and reacts to a 401 the
 * same way everywhere: clear the now-useless token and send the caller
 * back to `/login`.
 *
 * A 403 (logged in, but not authorized for *this* endpoint — e.g. a
 * non-Admin hitting `/identities/pending`) is deliberately **not**
 * handled here and is left to propagate as an `ApiError` — unlike a
 * dead token, "you're logged in but not allowed" isn't the same
 * situation on every page (the pending-approvals page shows an in-page
 * message for it; a future page might do something else entirely), so
 * that decision stays with the caller.
 */
export async function authedFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
	const token = getToken();

	if (token === null) {
		await goto(resolve('/login'));
		throw new ApiError(401, 'Not logged in.');
	}

	const headers = new Headers(options.headers);
	headers.set('Authorization', `Bearer ${token}`);

	try {
		return await apiFetch<T>(path, { ...options, headers });
	} catch (error) {
		if (error instanceof ApiError && error.status === 401) {
			clearToken();
			await goto(resolve('/login'));
		}

		throw error;
	}
}
