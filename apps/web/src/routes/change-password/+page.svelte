<script lang="ts">
	// Batch-34: GUI for POST /identities/{id}/change-password (UC-004),
	// complete and tested since Batch-22 but never given a screen —
	// curl was standing in for this one too, same as /register before
	// Batch-33.
	//
	// Two different fetch helpers on purpose, not one:
	// - `authedFetch` to load /me on mount — this page requires being
	//   logged in (same as every other page under this layout), and the
	//   endpoint itself needs the caller's own identity_id in the URL
	//   path, which only /me can provide.
	// - plain `apiFetch` (no bearer token) for the actual submit. The
	//   change-password endpoint is deliberately left open — see
	//   apps/api/routers/identity.py's own docstring — because knowing
	//   the *current* password is already its own form of proof. That
	//   matters here specifically because a wrong current password comes
	//   back as a 401 (CurrentPasswordIncorrectError). authedFetch treats
	//   *every* 401 as "the stored token is dead," clears it, and bounces
	//   the caller to /login — exactly wrong here, since a 401 from this
	//   endpoint means "wrong password," not "you got logged out."
	//   Routing this one call through plain apiFetch keeps that 401 as an
	//   ordinary ApiError this page shows inline instead.
	import { onMount } from 'svelte';
	import { resolve } from '$app/paths';
	import { authedFetch } from '$lib/api/authed-client';
	import { apiFetch, ApiError } from '$lib/api/client';

	let identityId = $state<string | null>(null);
	let loadError = $state<string | null>(null);

	let currentPassword = $state('');
	let newPassword = $state('');
	let errorMessage = $state<string | null>(null);
	let successMessage = $state<string | null>(null);
	let submitting = $state(false);

	onMount(async () => {
		try {
			const identity = await authedFetch<{ id: string }>('/identities/me');
			identityId = identity.id;
		} catch (error) {
			// A 401 here is a genuinely dead token — authedFetch already
			// redirected to /login by the time this runs, so there's
			// nothing left for this page to do with it.
			if (error instanceof ApiError && error.status === 401) {
				return;
			}

			loadError = error instanceof ApiError ? error.message : 'Could not load your identity.';
		}
	});

	async function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		errorMessage = null;
		successMessage = null;

		if (identityId === null) {
			return;
		}

		submitting = true;

		try {
			await apiFetch<unknown>(`/identities/${identityId}/change-password`, {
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

<h1>Change password</h1>

{#if loadError}
	<p role="alert">{loadError}</p>
{:else if identityId === null}
	<p>Loading…</p>
{:else}
	<form onsubmit={handleSubmit}>
		<label>
			Current password
			<input
				type="password"
				bind:value={currentPassword}
				required
				autocomplete="current-password"
			/>
		</label>

		<label>
			New password
			<input type="password" bind:value={newPassword} required autocomplete="new-password" />
		</label>

		{#if errorMessage}
			<p role="alert">{errorMessage}</p>
		{/if}

		{#if successMessage}
			<p>{successMessage}</p>
		{/if}

		<button type="submit" disabled={submitting}>
			{submitting ? 'Changing…' : 'Change password'}
		</button>
	</form>
{/if}

<p><a href={resolve('/me')}>Back</a></p>
