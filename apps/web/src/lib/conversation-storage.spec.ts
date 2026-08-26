// Plain `.spec.ts`, same reasoning client.spec.ts's own comment gives —
// no runes, nothing browser-specific beyond `localStorage` itself, which
// is stubbed directly rather than requiring the Playwright-backed
// "client" vitest project just to get a real one.

import { afterEach, describe, expect, it, vi } from 'vitest';
import {
	clearStoredConversationId,
	loadStoredConversationId,
	storeConversationId
} from './conversation-storage';

function stubLocalStorage(overrides: Partial<Storage> = {}) {
	const store = new Map<string, string>();
	const fake: Storage = {
		getItem: (key) => store.get(key) ?? null,
		setItem: (key, value) => {
			store.set(key, value);
		},
		removeItem: (key) => {
			store.delete(key);
		},
		clear: () => store.clear(),
		key: () => null,
		length: 0,
		...overrides
	};
	vi.stubGlobal('localStorage', fake);
	return fake;
}

afterEach(() => {
	vi.unstubAllGlobals();
});

describe('conversation-storage', () => {
	it('returns null when nothing has been stored yet', () => {
		stubLocalStorage();

		expect(loadStoredConversationId()).toBeNull();
	});

	it('round-trips a stored conversationId', () => {
		stubLocalStorage();

		storeConversationId('11111111-1111-1111-1111-111111111111');

		expect(loadStoredConversationId()).toBe('11111111-1111-1111-1111-111111111111');
	});

	it('clears a stored conversationId', () => {
		stubLocalStorage();

		storeConversationId('11111111-1111-1111-1111-111111111111');
		clearStoredConversationId();

		expect(loadStoredConversationId()).toBeNull();
	});

	it('degrades to a no-op when localStorage throws (e.g. private browsing)', () => {
		stubLocalStorage({
			getItem: () => {
				throw new Error('storage disabled');
			},
			setItem: () => {
				throw new Error('storage disabled');
			},
			removeItem: () => {
				throw new Error('storage disabled');
			}
		});

		// None of these should throw — the whole point of wrapping every
		// call in try/catch in conversation-storage.ts.
		expect(() => storeConversationId('x')).not.toThrow();
		expect(() => clearStoredConversationId()).not.toThrow();
		expect(loadStoredConversationId()).toBeNull();
	});
});
