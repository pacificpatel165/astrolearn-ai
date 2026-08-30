<script lang="ts">
	// Batch-33: the self-serve signup screen — POST /identities (UC-001)
	// has existed and been fully tested since Batch-16; nobody had built
	// the GUI for it yet (curl was standing in for this screen since
	// then). Deliberately unauthenticated, like /login — apiFetch, not
	// authedFetch, since there's no token yet at the point someone is
	// signing up.
	//
	// No actor_type field: the schema already defaults it to USER, and
	// that's the only sensible value for a human filling out a form
	// (SERVICE/SYSTEM identities aren't created this way) — asking for it
	// would just be a confusing extra field with one real answer.
	//
	// requested_role is a closed set (Student/Parent/Teacher, never
	// Admin) enforced twice over on the backend — SelfServeRole at the
	// schema boundary, SELF_SERVE_ROLES again inside RegisterIdentity
	// itself (see that use case's own comment for why both exist). The
	// <select> below mirrors that same closed set; it's a convenience for
	// the user, not the actual enforcement.
	import { goto } from '$app/navigation';
	import { resolve } from '$app/paths';
	import { apiFetch, ApiError } from '$lib/api/client';

	const SELF_SERVE_ROLES = ['Student', 'Parent', 'Teacher'] as const;

	let email = $state('');
	let password = $state('');
	let displayName = $state('');
	let requestedRole = $state<(typeof SELF_SERVE_ROLES)[number]>('Student');
	let errorMessage = $state<string | null>(null);
	let submitting = $state(false);

	async function handleSubmit(event: SubmitEvent) {
		event.preventDefault();
		errorMessage = null;
		submitting = true;

		try {
			// Response (the created Identity) is intentionally unused —
			// this screen's only job is triggering registration and
			// redirecting; nothing here needs to render the result.
			await apiFetch<unknown>('/identities', {
				method: 'POST',
				body: JSON.stringify({
					email,
					password,
					display_name: displayName,
					requested_role: requestedRole
				})
			});

			// Not auto-logged-in: every self-registered identity lands in
			// PENDING_VERIFICATION regardless of claimed role (Batch-23b) —
			// an Admin has to activate it first, so logging in right now
			// would just fail with InvalidIdentityStateError anyway. Send
			// the caller to /login with a flag /login reads to show a
			// "check back after approval" message instead of a login form
			// that's guaranteed to reject them today.
			await goto(resolve('/login?registered=1'));
		} catch (error) {
			// EmailAlreadyRegisteredError and InvalidPasswordPolicyError
			// (too short — PlainPassword's own rule) both land here as an
			// ApiError; RoleNotEligibleForSelfRegistrationError can't in
			// practice, since the <select> below never offers "Admin" to
			// begin with.
			errorMessage =
				error instanceof ApiError ? error.message : 'Something went wrong. Please try again.';
		} finally {
			submitting = false;
		}
	}
</script>

<!-- Batch-38b: previously no wrapper at all — this was the page that
     never got the background treatment in the first pass. Background
     image is global now (app.css's body rule), so just
     `.center-viewport` here, same as /login and the welcome page. -->
<div class="center-viewport">
	<div class="card stack">
		<h1>Register</h1>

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
					autocomplete="new-password"
				/>
			</div>

			<div class="field">
				<label for="display-name">Display name</label>
				<input
					id="display-name"
					type="text"
					bind:value={displayName}
					required
					maxlength="100"
					autocomplete="name"
				/>
			</div>

			<div class="field">
				<label for="requested-role">I am a</label>
				<select id="requested-role" bind:value={requestedRole}>
					{#each SELF_SERVE_ROLES as role (role)}
						<option value={role}>{role}</option>
					{/each}
				</select>
			</div>

			{#if errorMessage}
				<p class="alert alert-error" role="alert">{errorMessage}</p>
			{/if}

			<button class="btn" type="submit" disabled={submitting}>
				{submitting ? 'Registering…' : 'Register'}
			</button>
		</form>

		<p class="muted"><a href={resolve('/login')}>Already have an account? Log in</a></p>
	</div>
</div>
