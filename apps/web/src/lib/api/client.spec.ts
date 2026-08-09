// Plain `.spec.ts`, not `.svelte.spec.ts` — client.ts has no runes and
// needs nothing browser-specific, so it belongs in vite.config.ts's
// "server" (plain Node) vitest project, not the Playwright-backed one.

import { afterEach, describe, expect, it, vi } from 'vitest';
import { apiFetch } from './client';

function mockFetchOnce(response: { ok: boolean; status: number; json: () => Promise<unknown> }) {
	const fetchMock = vi.fn().mockResolvedValue(response as Response);
	vi.stubGlobal('fetch', fetchMock);
	return fetchMock;
}

afterEach(() => {
	vi.unstubAllGlobals();
});

describe('apiFetch', () => {
	it('returns the parsed JSON body on success', async () => {
		mockFetchOnce({ ok: true, status: 200, json: async () => ({ hello: 'world' }) });

		const result = await apiFetch<{ hello: string }>('/ping');

		expect(result).toEqual({ hello: 'world' });
	});

	it('requests the given path against PUBLIC_API_BASE_URL', async () => {
		const fetchMock = mockFetchOnce({ ok: true, status: 200, json: async () => ({}) });

		await apiFetch('/identities/me');

		expect(fetchMock).toHaveBeenCalledWith(
			expect.stringContaining('/identities/me'),
			expect.anything()
		);
	});

	it('throws ApiError carrying the response status and detail message', async () => {
		mockFetchOnce({
			ok: false,
			status: 401,
			json: async () => ({ detail: 'Could not validate credentials.' })
		});

		await expect(apiFetch('/identities/me')).rejects.toMatchObject({
			name: 'ApiError',
			status: 401,
			message: 'Could not validate credentials.'
		});
	});

	it('falls back to a generic message when the body has no string detail', async () => {
		// Shape of a FastAPI request-validation 422 — detail is a list of
		// per-field errors, not a string (see client.ts's own docstring
		// on this known simplification).
		mockFetchOnce({
			ok: false,
			status: 422,
			json: async () => ({ detail: [{ msg: 'field error' }] })
		});

		await expect(apiFetch('/identities')).rejects.toMatchObject({
			status: 422,
			message: 'Request failed with status 422.'
		});
	});

	it('falls back to a generic message when the body is not valid JSON', async () => {
		mockFetchOnce({
			ok: false,
			status: 500,
			json: async () => {
				throw new Error('not json');
			}
		});

		await expect(apiFetch('/identities/me')).rejects.toMatchObject({
			status: 500,
			message: 'Request failed with status 500.'
		});
	});
});
