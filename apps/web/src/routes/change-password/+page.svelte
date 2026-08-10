<script lang="ts">
	// Batch-34: GUI for POST /identities/{id}/change-password (UC-004),
	// complete and tested since Batch-22 but never given a screen —
	// curl was standing in for this one too, same as /register before
	// Batch-33.
	//
	// Batch-38a: no longer fetches /me itself — reads the shared
	// current-identity store instead, the same one Nav and /me now both
	// read (see that store's own comment). Only needs `id` off it, to
	// build the endpoint's URL.
	//
	// The actual submit still deliberately uses plain `apiFetch`, not
	// `authedFetch`. `change_password` is intentionally an open endpoint
	// (see apps/api/routers/identity.py's own docstring) — a correct
	// *current* password is its own proof — so a 401 from it means
	// `CurrentPasswordIncorrectError`, never a dead session token.
	// `authedFetch` treats *every* 401 as "the stored token is dead,"
	// which would have silently logged the caller out and redirected to
	// `/login` on a simple wrong-password typo, losing the error
	// message entirely. Routing this one call around that shared
	// helper keeps the 401 as an ordinary in-page `ApiError`.
	import { resolve } from '$app/paths';
	import { apiFetch, ApiError } from '$lib/api/client';
	import {
		getCurrentIdentity,
		isCurrentIdentityLoaded
	} from '$lib/auth/current-identity.svelte';

	const identity = $derived(getCurrentIdentity());
	const loaded = $derived(isCurrentIdentityLoaded());

	let currentPassword = $state('');
	let newPassword = $state('');
	let errorMessage = $state<string | null>(null);
	let successMessage = $state<string | null>(null);
	let submitting = $state(false);

	async function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		errorMessage = null;
		successMessage = null;

		if (identity === null) {
			return;
		}

		submitting = true;

		try {
			await apiFetch<unknown>(`/identities/${identity.id}/change-password`, {
				method: 'POST',
				body: JSON.stringify({
					current_password: currentPassword,
					new_password: newPassword
				})
			});

			successMessage = 'Password changed.';
			currentPassword = '';
			newPassword = '';
		} catch (error) {
			// CurrentPasswordIncorrectError (401), InvalidPasswordPolicyError
			// (422 — too short) and NewPasswordMustDifferFromCurrentError
			// (422 — same as current) all land here as a plain ApiError,
			// same handling regardless of which one it was — see
			// apps/api/routers/identity.py's change_password docstring for
			// the full list this endpoint can raise.
			errorMessage =
				error instanceof ApiError ? error.message : 'Something went wrong. Please try again.';
		} finally {
			submitting = false;
		}
	}
</script>

<div class="card stack">
	<h1>Change password</h1>

	{#if !loaded}
		<p>Loading…</p>
	{:else if identity === null}
		<p class="alert alert-error" role="alert">
			Could not load your identity. Try <a href={resolve('/login')}>logging in</a> again.
		</p>
	{:else}
		<form onsubmit={handleSubmit} class="stack">
			<div class="field">
				<label for="current-password">Current password</label>
				<input
					id="current-password"
					type="password"
					bind:value={currentPassword}
					required
					autocomplete="current-password"
				/>
			</div>

			<div class="field">
				<label for="new-password">New password</label>
				<input
					id="new-password"
					type="password"
					bind:value={newPassword}
					required
					autocomplete="new-password"
				/>
			</div>

			{#if errorMessage}
				<p class="alert alert-error" role="alert">{errorMessage}</p>
			{/if}

			{#if successMessage}
				<p class="alert alert-info">{successMessage}</p>
			{/if}

			<button class="btn" type="submit" disabled={submitting}>
				{submitting ? 'Changing…' : 'Change password'}
			</button>
		</form>
	{/if}

	<p class="muted"><a href={resolve('/me')}>Back to profile</a></p>
</div>
