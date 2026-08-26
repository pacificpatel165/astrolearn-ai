// Batch 11 ("Resume conversation", AskUserQuestion): remembers the
// current /ask conversationId in localStorage, not sessionStorage — the
// gap being fixed is "closing and relaunching the whole browser loses
// history," which sessionStorage's own tab-lifetime scope wouldn't fix.
//
// Every function swallows a thrown localStorage access (private
// browsing / storage disabled in some browsers can make it throw
// rather than just no-op) — losing the ability to resume a
// conversation across reloads is a real but minor degradation, not
// something worth surfacing as an error to the learner.

const STORAGE_KEY = 'astrolearn:ask:conversationId';

export function loadStoredConversationId(): string | null {
	try {
		return localStorage.getItem(STORAGE_KEY);
	} catch {
		return null;
	}
}

export function storeConversationId(conversationId: string): void {
	try {
		localStorage.setItem(STORAGE_KEY, conversationId);
	} catch {
		// Storage unavailable — the conversation still works for this
		// page load, it just won't resume after a reload.
	}
}

export function clearStoredConversationId(): void {
	try {
		localStorage.removeItem(STORAGE_KEY);
	} catch {
		// Nothing to clean up if storage was never reachable.
	}
}
