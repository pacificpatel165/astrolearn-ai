// Batch-27: holds the caller's bearer token in memory, backed by
// localStorage so a page reload doesn't silently log someone out.
//
// A `.svelte.ts` file (not plain `.ts`) because it uses `$state` —
// Svelte 5's runes only work inside `.svelte`/`.svelte.js`/`.svelte.ts`
// files, which is also why the matching test file is
// `session.svelte.test.ts`, not `session.spec.ts` (see vite.config.ts's
// "client"-vs-"server" vitest project split: only `*.svelte.{test,spec}`
// files run in a real browser, which is what `$state` and `localStorage`
// both need).
//
// Exposed as functions (`getToken`/`setToken`/`clearToken`), not as a
// directly-exported `let` — a consuming component reading the exported
// binding does stay live-reactive either way, but routing every write
// through `setToken`/`clearToken` is what keeps the localStorage mirror
// from ever going stale; a component that could reassign the state
// directly could just as easily forget the localStorage half.

const STORAGE_KEY = 'astrolearn.access_token';

function readStoredToken(): string | null {
	// SvelteKit renders this module on the server too (SSR), where
	// `localStorage` doesn't exist at all — guard rather than crash.
	if (typeof localStorage === 'undefined') {
		return null;
	}

	return localStorage.getItem(STORAGE_KEY);
}

let token = $state<string | null>(readStoredToken());

export function getToken(): string | null {
	return token;
}

export function isLoggedIn(): boolean {
	return token !== null;
}

export function setToken(value: string): void {
	token = value;
	localStorage.setItem(STORAGE_KEY, value);
}

export function clearToken(): void {
	token = null;
	localStorage.removeItem(STORAGE_KEY);
}
