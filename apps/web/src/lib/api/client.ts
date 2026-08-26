// Thin fetch wrapper around the FastAPI backend (apps/api) — Batch-27's
// answer to "how does every future screen talk to the API," so that
// answer only needs to exist once, in one place, instead of being
// reinvented per page.
//
// Deliberately not a generated OpenAPI client (FastAPI can emit one):
// this project's whole point is learning the pieces by hand, one at a
// time, same reason Batch-16 hand-wrote the FastAPI layer instead of
// reaching for a scaffold. A generated client is a real, sensible
// upgrade once the API surface is large enough that hand-written types
// start drifting from it — not yet, with two consumed endpoints.

import { PUBLIC_API_BASE_URL } from '$env/static/public';

/**
 * Thrown when the API responds with a non-2xx status. Carries the HTTP
 * status code separately from the message, since callers sometimes need
 * to branch on the status itself (e.g. `/me`'s handling of a 401 by
 * clearing a now-invalid stored token), not just show the message.
 */
export class ApiError extends Error {
	constructor(
		public readonly status: number,
		message: string
	) {
		super(message);
		this.name = 'ApiError';
	}
}

/**
 * Extract a human-readable message from a FastAPI error body.
 *
 * Handles the one shape this project's error handler always produces
 * for domain errors — `{"detail": "some message"}` (see
 * apps/api/errors.py's `identity_domain_error_handler`) — and falls back
 * to a generic message otherwise.
 *
 * **Known simplification, tracked not hidden:** FastAPI's own request
 * validation errors (422s from a malformed request body, before a
 * request even reaches a use case) use a *different* shape —
 * `{"detail": [{"loc": [...], "msg": "...", ...}, ...]}`, a list of
 * per-field errors, not a single string. This falls back to the generic
 * message for that case rather than rendering per-field detail; worth
 * revisiting once a form actually needs field-level validation errors
 * from the API, not just the domain-level ones this project has today.
 */
async function extractErrorMessage(response: Response): Promise<string> {
	const body: unknown = await response.json().catch(() => null);

	if (
		body !== null &&
		typeof body === 'object' &&
		'detail' in body &&
		typeof (body as { detail: unknown }).detail === 'string'
	) {
		return (body as { detail: string }).detail;
	}

	return `Request failed with status ${response.status}.`;
}

/**
 * Call the API and parse the JSON response, throwing `ApiError` for any
 * non-2xx response.
 *
 * `path` is joined onto `PUBLIC_API_BASE_URL` as-is (e.g.
 * `/identities/authenticate`) — callers own the leading slash, same as
 * every route already defined in apps/api/routers/identity.py.
 */
export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
	// `RequestInit["headers"]` (`HeadersInit`) can be a plain object, a
	// `[string, string][]`, or a `Headers` instance — none of which
	// spread correctly as `{ ...options.headers }` (a `Headers` instance
	// in particular has no own enumerable properties, so spreading it
	// silently drops every header). Routing through the real `Headers`
	// constructor handles all three input shapes correctly instead.
	const headers = new Headers(options.headers);
	// Batch 10: the first multipart caller (`POST /documents`'s file
	// upload) broke against this — forcing `application/json` here
	// stomps the `multipart/form-data; boundary=...` header the browser
	// would otherwise set for a `FormData` body, and a hand-set
	// multipart Content-Type can't reproduce the boundary `fetch`
	// generates internally. Skipping this for `FormData` lets the
	// browser set its own correct header instead.
	if (!headers.has('Content-Type') && !(options.body instanceof FormData)) {
		headers.set('Content-Type', 'application/json');
	}

	const response = await fetch(`${PUBLIC_API_BASE_URL}${path}`, {
		...options,
		headers
	});

	if (!response.ok) {
		throw new ApiError(response.status, await extractErrorMessage(response));
	}

	// Batch 10b: `DELETE /documents/{id}` was the first caller to return
	// `204 No Content` — an empty body. `response.json()` throws a
	// `SyntaxError` on empty input, which every caller here was letting
	// escape uncaught, so a *successful* delete surfaced to the user as
	// "Could not delete that document." (the delete had already
	// happened; only the response parsing failed). 204 has no body by
	// definition, so it's returned as `undefined` rather than parsed —
	// callers that expect a body (`T` other than `void`) are on 2xx
	// statuses that actually send one.
	if (response.status === 204) {
		return undefined as T;
	}

	return response.json() as Promise<T>;
}
