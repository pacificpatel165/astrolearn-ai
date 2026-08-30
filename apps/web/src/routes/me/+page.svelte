<script lang="ts">
	// Batch-27: the "does the token actually work" checkpoint — calls
	// GET /identities/me (Batch-23) with the stored bearer token. This is
	// the first place the frontend proves a round trip end to end:
	// register/activate an identity, log in here, land here, see real
	// data that came from Postgres through FastAPI through fetch.
	//
	// Batch-38a: no longer does its own fetch — reads the shared
	// current-identity store instead (populated once by the root
	// layout's onMount, see that store's own comment for why), same data
	// Nav itself reads. "Pending approvals", "Change password", and "Log
	// out" all moved into Nav, available from every page now instead of
	// only this one — this page's job narrows to just showing the
	// caller's own profile.
	import { resolve } from '$app/paths';
	import {
		getCurrentIdentity,
		isCurrentIdentityLoaded,
		refreshCurrentIdentity
	} from '$lib/auth/current-identity.svelte';
	import { authedFetch } from '$lib/api/authed-client';
	import { ApiError } from '$lib/api/client';
	import { statusBadgeClass } from '$lib/status';
	import { roleBadgeClass } from '$lib/role';

	const identity = $derived(getCurrentIdentity());
	const loaded = $derived(isCurrentIdentityLoaded());

	// Session 3, Batch 16: inline display-name self-edit, right on the
	// profile page — no separate route, unlike /change-password, since
	// there's no sensitive current-value confirmation step needed here
	// (see ChangeDisplayName's own docstring: no "must differ"/"must
	// verify" rule). `editing` toggles between the plain welcome heading
	// and an inline input + Save/Cancel, seeded from the identity's
	// current name each time editing starts.
	let editing = $state(false);
	let displayNameInput = $state('');
	let errorMessage = $state<string | null>(null);
	let submitting = $state(false);

	function startEditing() {
		if (identity === null) {
			return;
		}
		displayNameInput = identity.display_name;
		errorMessage = null;
		editing = true;
	}

	function cancelEditing() {
		editing = false;
		errorMessage = null;
	}

	async function saveDisplayName(event: SubmitEvent) {
		event.preventDefault();
		errorMessage = null;
		submitting = true;

		try {
			await authedFetch<unknown>('/identities/me/change-display-name', {
				method: 'POST',
				body: JSON.stringify({ display_name: displayNameInput })
			});

			// Refetches GET /me so both this page and Nav (which shares the
			// same store) pick up the new name immediately, rather than
			// each holding a stale copy until their next independent fetch.
			await refreshCurrentIdentity();
			editing = false;
		} catch (error) {
			errorMessage =
				error instanceof ApiError ? error.message : 'Something went wrong. Please try again.';
		} finally {
			submitting = false;
		}
	}
</script>

{#if !loaded}
	<p>Loading…</p>
{:else if identity}
	<div class="card stack">
		<!-- Batch-38b follow-up: role badge(s) moved up beside the welcome
		     line instead of sitting in their own row further down the
		     card — "who is this, and what's their role" reads as one
		     glance now, not two separate pieces of the page. -->
		<div class="row" style="justify-content: space-between;">
			<h1>Welcome, {identity.display_name || identity.email}</h1>
			<span class="row">
				{#each identity.roles as role (role)}
					<span class={roleBadgeClass(role)}>{role}</span>
				{/each}
			</span>
		</div>
		<p>
			Status: <span class={statusBadgeClass(identity.status)}>{identity.status}</span>
		</p>

		{#if !editing}
			<p class="row" style="justify-content: space-between;">
				<span>Display name: {identity.display_name}</span>
				<button class="btn" type="button" onclick={startEditing}>Edit</button>
			</p>
		{:else}
			<form onsubmit={saveDisplayName} class="stack">
				<div class="field">
					<label for="display-name">Display name</label>
					<input
						id="display-name"
						type="text"
						bind:value={displayNameInput}
						required
						maxlength="100"
						autocomplete="name"
					/>
				</div>

				{#if errorMessage}
					<p class="alert alert-error" role="alert">{errorMessage}</p>
				{/if}

				<div class="row">
					<button class="btn" type="submit" disabled={submitting}>
						{submitting ? 'Saving…' : 'Save'}
					</button>
					<button class="btn" type="button" onclick={cancelEditing} disabled={submitting}>
						Cancel
					</button>
				</div>
			</form>
		{/if}
	</div>
{:else}
	<p class="alert alert-error" role="alert">
		Could not load your identity. Try <a href={resolve('/login')}>logging in</a> again.
	</p>
{/if}
