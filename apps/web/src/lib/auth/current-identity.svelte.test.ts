// Batch-38a. Same "client" vitest project as session.svelte.test.ts,
// for the same reason — this module uses `$state`.
//
// Only the token-less branch of refreshCurrentIdentity() is covered
// here (no real network call needed) — the "token exists, fetch
// succeeds/fails" branches go through authedFetch -> apiFetch -> a real
// `fetch()` call, which would need fetch mocking to test in isolation.
// A reasonable future addition, not done here to keep this batch's
// scope to what's cheaply testable without introducing a mocking
// pattern this project hasn't needed yet.

import { afterEach, describe, expect, it } from 'vitest';
import { clearToken } from './session.svelte';
import {
	clearCurrentIdentity,
	getCurrentIdentity,
	isCurrentIdentityLoaded,
	refreshCurrentIdentity
} from './current-identity.svelte';

afterEach(() => {
	clearToken();
	clearCurrentIdentity();
});

describe('current identity store', () => {
	it('starts with no identity, not yet loaded', () => {
		expect(getCurrentIdentity()).toBeNull();
		expect(isCurrentIdentityLoaded()).toBe(false);
	});

	it('refreshCurrentIdentity with no stored token resolves to null and marks loaded', async () => {
		await refreshCurrentIdentity();

		expect(getCurrentIdentity()).toBeNull();
		expect(isCurrentIdentityLoaded()).toBe(true);
	});

	it('clearCurrentIdentity resets back to null', async () => {
		await refreshCurrentIdentity();

		clearCurrentIdentity();

		expect(getCurrentIdentity()).toBeNull();
	});
});
