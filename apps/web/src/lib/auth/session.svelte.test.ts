// Named `session.svelte.test.ts`, not `session.spec.ts` — this exercises
// real `localStorage`, which only exists in vite.config.ts's Playwright-
// backed "client" project, not the plain-Node "server" one (see
// session.svelte.ts's own comment on why the split matters).

import { afterEach, describe, expect, it } from 'vitest';
import { clearToken, getToken, isLoggedIn, setToken } from './session.svelte';

afterEach(() => {
	clearToken();
});

describe('session token store', () => {
	it('starts with no token', () => {
		expect(getToken()).toBeNull();
		expect(isLoggedIn()).toBe(false);
	});

	it('setToken makes the token available and marks the caller logged in', () => {
		setToken('a-fake-token');

		expect(getToken()).toBe('a-fake-token');
		expect(isLoggedIn()).toBe(true);
	});

	it('setToken persists the token to localStorage', () => {
		setToken('a-fake-token');

		expect(localStorage.getItem('astrolearn.access_token')).toBe('a-fake-token');
	});

	it('clearToken removes the token from memory and localStorage', () => {
		setToken('a-fake-token');

		clearToken();

		expect(getToken()).toBeNull();
		expect(isLoggedIn()).toBe(false);
		expect(localStorage.getItem('astrolearn.access_token')).toBeNull();
	});
});
