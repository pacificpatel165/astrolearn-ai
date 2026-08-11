<script lang="ts">
	// Batch-27: the first real screen. Calls POST /identities/authenticate
	// (Batch-23's token-issuing endpoint) and, on success, stores the
	// returned bearer token via session.svelte.ts before moving on to
	// /me — which is what actually proves the token works, not just that
	// login "succeeded."
	import { page } from '$app/state';
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { apiFetch, ApiError } from '$lib/api/client';
	import { setToken } from '$lib/auth/session.svelte';
	import { refreshCurrentIdentity } from '$lib/auth/current-identity.svelte';

	// Batch-33: /register sends a caller here with ?registered=1 right
	// after a successful signup, since a freshly-registered identity is
	// always PENDING_VERIFICATION and can't actually log in yet — this
	// banner explains why, instead of just letting the first login
	// attempt fail with a confusing "invalid state" error and no context.
	const justRegistered = page.url.searchParams.get('registered') === '1';

	type TokenResponse = {
		access_token: string;
		token_type: string;
		identity: {
			id: string;
			email: string;
			actor_type: string;
			status: string;
			created_at: string;
		};
	};

	let email = $state('');
	let password = $state('');
	let errorMessage = $state<string | null>(null);
	let submitting = $state(false);

	async function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		errorMessage = null;
		submitting = true;

		try {
			const result = await apiFetch<TokenResponse>('/identities/authenticate', {
				method: 'POST',
				body: JSON.stringify({ email, password })
			});

			setToken(result.access_token);
			// Batch-38a: the root layout only fetches the current identity
			// once, on its own mount — it won't automatically notice this
			// setToken() call, since the layout itself never re-mounts on a
			// client-side navigation. Without this, Nav would keep showing
			// "Log in / Register" until the next full page reload, even
			// though the caller is now actually logged in.
			await refreshCurrentIdentity();
			await goto(resolve('/me'));
		} catch (error) {
			// InvalidCredentialsError and InvalidIdentityStateError (a
			// PENDING_VERIFICATION identity not yet Admin-approved) both
			// land here as an ApiError — see apps/api/errors.py for why
			// the former is deliberately vague ("wrong email or
			// password", never which one).
			errorMessage =
				error instanceof ApiError ? error.message : 'Something went wrong. Please try again.';
		} finally {
			submitting = false;
		}
	}
</script>

<!-- Batch-38b: background image is global now (app.css's body rule) —
     just `.center-viewport` here to vertically center the form. -->
<div class="center-viewport">
	<div class="card stack">
		<h1>Log in</h1>

		{#if justRegistered}
			<p class="alert alert-info">
				Registration submitted. An admin needs to approve your account before you can log in — check
				back soon.
			</p>
		{/if}

		<form onsubmit={handleSubmit} class="stack">
			<div class="field">
				<label for="email">Email</label>
				<input id="email" type="email" bind:value={email} required autocomplete="email" />
			</div>

			<div class="field">
				<label for="password">Password</label>
				<input
					id="password"
					type="password"
					bind:value={password}
					required
					autocomplete="current-password"
				/>
			</div>

			{#if errorMessage}
				<p class="alert alert-error" role="alert">{errorMessage}</p>
			{/if}

			<button class="btn" type="submit" disabled={submitting}>
				{submitting ? 'Logging in…' : 'Log in'}
			</button>
		</form>

		<p class="muted"><a href={resolve('/register')}>Don't have an account? Register</a></p>
	</div>
</div>
