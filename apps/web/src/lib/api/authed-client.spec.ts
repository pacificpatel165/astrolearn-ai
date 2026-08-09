// Plain `.spec.ts`, not `.svelte.spec.ts` — authed-client.ts itself has
// no runes, and both of its Svelte-runtime dependencies ($app/navigation
// and the session store) are mocked below rather than exercised for
// real, so this doesn't need a real browser/localStorage the way
// session.svelte.test.ts does.

import { afterEach, describe, expect, it, vi } from 'vitest';

const gotoMock = vi.fn();
vi.mock('$app/navigation', () => ({ goto: gotoMock }));

const getTokenMock = vi.fn();
const clearTokenMock = vi.fn();
vi.mock('$lib/auth/session.svelte', () => ({
	getToken: getTokenMock,
	clearToken: clearTokenMock
}));

// Imported after the mocks above so authed-client.ts picks up the mocked
// modules, not the real ones.
const { authedFetch } = await import('./authed-client');

function mockFetchOnce(response: { ok: boolean; status: number; json: () => Promise<unknown> }) {
	const fetchMock = vi.fn().mockResolvedValue(response as Response);
	vi.stubGlobal('fetch', fetchMock);
	return fetchMock;
}

afterEach(() => {
	vi.unstubAllGlobals();
	gotoMock.mockClear();
	getTokenMock.mockReset();
	clearTokenMock.mockClear();
});

describe('authedFetch', () => {
	it('attaches the stored token as an Authorization header', async () => {
		getTokenMock.mockReturnValue('a-real-token');
		const fetchMock = mockFetchOnce({ ok: true, status: 200, json: async () => ({}) });

		await authedFetch('/identities/me');

		const [, requestInit] = fetchMock.mock.calls[0];
		const headers = requestInit.headers as Headers;
		expect(headers.get('Authorization')).toBe('Bearer a-real-token');
	});

	it('redirects to /login without calling fetch when there is no token', async () => {
		getTokenMock.mockReturnValue(null);
		const fetchMock = mockFetchOnce({ ok: true, status: 200, json: async () => ({}) });

		await expect(authedFetch('/identities/me')).rejects.toMatchObject({ status: 401 });

		expect(gotoMock).toHaveBeenCalledWith('/login');
		expect(fetchMock).not.toHaveBeenCalled();
	});

	it('clears the token and redirects to /login on a 401 response', async () => {
		getTokenMock.mockReturnValue('a-now-expired-token');
		mockFetchOnce({ ok: false, status: 401, json: async () => ({ detail: 'nope' }) });

		await expect(authedFetch('/identities/me')).rejects.toMatchObject({ status: 401 });

		expect(clearTokenMock).toHaveBeenCalledOnce();
		expect(gotoMock).toHaveBeenCalledWith('/login');
	});

	it('does not clear the token or redirect on a 403 response', async () => {
		// A 403 means "logged in, not allowed" — not the same as a dead
		// token, so authedFetch must leave this one entirely to the caller.
		getTokenMock.mockReturnValue('a-valid-non-admin-token');
		mockFetchOnce({
			ok: false,
			status: 403,
			json: async () => ({ detail: 'Admin privileges required.' })
		});

		await expect(authedFetch('/identities/pending')).rejects.toMatchObject({ status: 403 });

		expect(clearTokenMock).not.toHaveBeenCalled();
		expect(gotoMock).not.toHaveBeenCalled();
	});
});
