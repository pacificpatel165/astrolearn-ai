# AstroLearn AI — Learning Log

> Session-by-session diary of what we built, what we learned, and why.
> **Newest entry is at the top — read that one first for current state.**
>
> This complements, not replaces, the other tracking docs:
> - `MASTER_PROGRESS.md` — the single source of truth for *what's done*.
> - `docs/engineering/journey/` — the big-picture narrative (milestones,
>   lessons learned) once a whole story is complete.
> - This file — the granular *why*: decisions, gaps found, dead ends,
>   things learned along the way, one session at a time.

---

## Session 48 (continued, part 3) — 2026-08-11 — Knowledge Batch-02: Facts get a real home

First code since the design arc closed. Straightforward once the design
was settled: `FactModel`/`fact_mapper.py`/`SqlAlchemyFactRepository`
follow `RoleModel`/`role_mapper.py`/`SqlAlchemyRoleRepository`'s shape
almost exactly, same as Batch-01's domain layer followed Identity's.
One real difference worth naming: `role_mapper.py` generates its own
`created_at` (Role the entity has none), but `fact_mapper.py` round-trips
`Fact.created_at` unchanged — it's a genuine value the aggregate already
carries from `Fact.create()`, not infrastructure bookkeeping. Getting
that distinction right is what "one file knows both shapes" is for:
the mapper is exactly where a copy-paste from `role_mapper.py` would
have silently introduced a bug (overwriting a real timestamp with a
fake one).

Also decided, explicitly, not to index `facts.topic` in this batch even
though Batch-04 ("topic-aware querying") is only two batches away and
will obviously want one — same "add it when something asks for it"
discipline this whole project runs on. Recorded in `fact_model.py`'s own
docstring so it isn't a mystery later, not left implicit.

`bash` is still unable to reach this project's UNC-mounted path this
session — confirmed again by trying to at least syntax-check the new
files before handing them over, which failed the same way it has all
session. Prashant runs `alembic upgrade head` (new migration `0003`)
and `pytest` locally and reports back, same as every batch since this
limitation first showed up.

---

## Session 48 (continued, part 2) — 2026-08-11 — Closing the design arc: cross-talk between the two verticals

Once the two-vertical split (ADR-010) was clear, Prashant asked for the
two flows walked through in real detail — Generate Quiz/Flashcard and
the open chat/query box — as domain flow diagrams. Writing them out end
to end surfaced something the earlier discussion glossed over: I'd said
Quiz/Flashcard generation "doesn't need an LLM," which was wrong for
anything beyond the most bare-bones version — turning a Fact into a real
question (especially with multiple-choice distractors) needs the LLM the
same way the open-query path does. The actual difference between the two
flows isn't "LLM vs. no LLM," it's *what feeds the LLM* and *how it's
retrieved*: a cheap topic-tag filter over curated Facts, versus embedding
+ vector search over arbitrary ingested Chunks.

That correction led somewhere useful: once both flows were drawn out
properly, five concrete ways the two verticals could reinforce each
other instead of staying fully separate became obvious — cache generated
questions instead of re-asking the LLM for the same Fact, a no-LLM
templated fallback for when quota's out, a confidence guard on
open-query answers (skip the LLM below a similarity threshold rather
than let it guess), embedding Facts into the *same* vector index as
Chunks so an open query can land a guaranteed-correct Fact hit instead
of only ever getting an LLM-composed one, and a promote-to-Fact
workflow letting a good chat answer become a permanent curated Fact.
Prashant confirmed all five are worth building in — recorded as
ADR-011, with the "why not just keep them fully separate" alternative
written up and rejected for real reasons (repeated LLM calls, no
degrade path, no confidence signal, no way for good answers to become
reusable content), not just because more features sounded nice.

**Documented, no code yet:** `Domain Interactions.md` gained three new
flow diagrams (open query refined, Quiz/Flashcard generation, and the
cross-talk diagram itself) alongside the two that already existed.
`MASTER_PROGRESS.md`'s batch plans for both verticals got extended with
where each of the five points actually lands (Vertical A Batch-07 for
caching/fallback; Vertical B Batches 04/05/07 for indexing, the
confidence guard, and promotion). Batch-01's own section got a closing
note pointing forward to this, deliberately without rewriting anything
that was already built and correct.

Next real decision: which vertical to start coding first — Fact/Topic
Batch-02 (persistence, picks up where Batch-01 left off) or the
Document/Chunk vertical's own Batch-01 design discussion (chunking
strategy, ingestion format — not yet had, same as this whole arc
started by *not* skipping that discussion for Fact/Topic either).

---

## Session 48 (continued) — 2026-08-11 — Correcting course: Fact/Topic isn't the whole Knowledge Domain

Same session as the entry below, continued after Batch-01 shipped. I
answered Prashant's "are we covering everything" question by proposing
ADR-009 — replacing the originally documented Documents/Chunks scope
with Facts/Topics — and, once he picked "Facts is the real design;
update the docs," went ahead and edited four architecture docs plus
wrote the ADR in the same turn.

**That moved faster than his actual understanding.** His next message
made clear the framing was wrong: he asked specifically why "Document
Processing" disappeared from the Responsibility Matrix, and stated
plainly that his original intent was literally "upload a document and
process it in chunks" — not a hand-curated Fact list. He also asked me
to stop and explain before changing anything further, which I did.

**The real gap in ADR-009's original reasoning:** it optimized for one
half of the product goal (Quiz/Flashcard generation, where Fact genuinely
fits well) and silently dropped the other half — open-ended learner
querying ("anybody can query their Astronomy question... if somebody
cannot query in a wider perspective then what is the use of LLM?"). A
fixed, hand-authored Fact list cannot serve open querying at any size;
that requires retrieval over ingested content, which is what Documents/
Chunks are for. The two aren't alternatives — they're different tools
for different halves of the goal.

**Resolution, reached through discussion rather than another single
AskUserQuestion pick:** Fact/Topic and Document/Chunk become two
parallel, coexisting verticals in the Knowledge Domain — Fact/Topic
(ADR-009, unchanged) feeds Quiz/Flashcard; Document/Chunk (new,
ADR-010) feeds open query, with embedding generation and vector search
explicitly staying in AI Intelligence, not Knowledge, consistent with
how Question Generation is already split from AI Intelligence's
assistance elsewhere in these docs.

**Process lesson, worth naming plainly:** an `AskUserQuestion` selection
answers the specific question asked, not everything adjacent to it. "Facts
is the real design; update the docs" was a real answer to "how should we
resolve this specific divergence," but I treated it as license to act on
four files and a new ADR immediately, rather than checking the concrete
consequence (losing "Document Processing" as a named responsibility)
against what Prashant actually wanted before writing it down. Explaining
the reasoning *before* editing docs — which is what happened once he
pushed back — is the safer order for any change that reinterprets
previously agreed scope, not just this one.

`Domain Model.md`, `Business Capability Map.md`, `Capability
Ownership.md`, `Responsibility Matrix.md`, `MASTER_PROGRESS.md`, and
`ADR-009.md` (via a same-day Refinement section, not a rewrite) all
updated; `ADR-010.md` added. Next: the Document/Chunk vertical needs its
own architecture-before-code discussion — chunking strategy and
ingestion format aren't decided yet — before any batch plan for it gets
numbered for real.

---

## Session 48 — 2026-08-11 — Knowledge Domain kickoff: the second bounded context

The first session working outside Identity since this whole project
started. The interesting question wasn't "what does a Fact look like" —
it was whether the patterns learned building Identity (ADR-005's
`domains/`/`apps/` split, ports satisfied structurally, value objects
that validate themselves, thin use cases, defer persistence until the
domain shape has settled) actually *generalize*, or whether they were
secretly Identity-shaped and would need rework for a second domain.

They generalized cleanly. `FactId` is `IdentityId` with the names
changed; `FactContent`/`Topic` are `RoleName`/`Description` with the
names changed; `Fact.create()` records an event and gets pulled the same
way `Identity.create()` does; `FactRepository` is `IdentityRepository`
with two methods instead of six. Nothing about the *shape* needed
rethinking — only the actual domain content (what fields, what
invariants) needed real design attention, which is exactly the point of
having settled architecture: the boilerplate-shaped decisions stop being
decisions at all, and the whole conversation with Prashant before
writing any code could focus on what a Fact actually is (a discrete,
flashcard-sized piece of content, not a Document+Chunks pair), not on
where files go.

**Scoping discipline carried over too, deliberately.** Same as
Batch-39a's narrow scope (repository only, not the retrofit, not the
GUI), this first Knowledge batch stopped at domain + use cases,
in-memory only — no real Postgres table, no HTTP endpoint, no GUI.
`apps/knowledge/` doesn't even have a `composition.py` yet, matching the
exact reasoning `apps/identity/composition.py` itself gave for being
deferred twice early on: a composition root's job is binding real
adapters, and there isn't one yet. Building all four layers (domain,
persistence, API, GUI) in one sitting for a design that's less than a
day old would have meant re-doing at least one of them once the shape
proved wrong under real use — cheaper to let the design sit at the
domain/use-case layer, provable by tests alone, before committing to a
schema.

Next: real persistence for Facts (probably following the exact
`roles`-table playbook — port already has the shape a SQLAlchemy adapter
needs), then an HTTP surface, then GUI — in whatever order Prashant
wants to tackle next.

---

## Session 47 — 2026-08-10 — Nav polish, the admin dashboard, and starting Role management for real

A long session, four real pieces of work: closing out Batch-38b's rough
edges, Batch-38c (list-all-identities), Batch-38d (the admin dashboard +
a welcome-page detour), and the first sub-batch of real Role management.

**The nav polish round taught a debugging lesson worth keeping.** Three
separate reports — hover states looking wrong, scrolling freezing after
login, an Admin's extra nav link wrapping onto a second row — turned out
to share one root cause each time they got dug into properly rather than
patched symptom-by-symptom: `backdrop-filter: blur()` on both `.nav` and
`.card`, combined at first with `background-attachment: fixed`, made the
browser recompute the blur against a changing background on *every*
scroll frame. Removing `fixed` alone quieted it on short pages but not
longer ones (admin's table), which is what proved the blur itself — not
just its pairing with `fixed` — was the real cost on modest hardware.
Once that was gone, `position: sticky` (which Prashant then asked for,
so the nav stays visible instead of scrolling away) became *safe* to
add, where it wouldn't have been with the blur still in place. Worth
remembering generally: a symptom that resurfaces after a partial fix
usually means the diagnosis was half right, not that the fix didn't
work.

**A real, avoidable bug: pointer capture swallowing button clicks.**
The welcome page's draggable card puts a `pointerdown` handler on the
whole card so any part of it can start a drag. The Re-center button
lives inside that same card — so clicking it also fires the card's
`pointerdown` first, which calls `setPointerCapture()` and starts a
drag *before* the button's own `click` can register. The fix was one
guard clause (skip starting a drag if the pointerdown originated inside
a `<button>`), but the lesson is more general: attaching a broad
gesture handler to a container that also holds interactive children
needs an explicit exclusion, every time, not just when it happens to
get noticed.

**Batch-39a — the first sub-batch of Role management — was scoped
deliberately narrow.** The full feature (a real Role catalog, admin-
facing assign/revoke, retrofitting registration to reuse shared roles,
and the GUI for all of it) is closer to a small second vertical slice
than a single gap-fill, so it got split into four sub-batches (39a–39d)
up front, the same way Batch-38 did, rather than attempted as one large
change. 39a itself stayed scoped to exactly what `RegisterIdentity`'s
own comment has been flagging since Batch-07/09 — a `RoleRepository`
port, a real `roles` table, and the SQLAlchemy adapter — and
deliberately did *not* touch how `identities.roles` is stored (still an
embedded JSON snapshot, not a foreign key). Giving the Role catalog
itself a home didn't require also normalizing the identity-to-role
relationship in the same pass; that's a separate, bigger schema
decision with no use case asking for it yet, and conflating the two
would have made a small, closeable sub-batch into an open-ended one.

**Batch-39b, same session — a limitation worth writing down rather than
quietly working around.** Wiring `AssignRole`/`RevokeRole` up to the new
`RoleRepository` surfaced something the aggregate's existing
`assign_role()`/`revoke_role()` methods were built around but Batch-39a
didn't force a decision on yet: `Role.__eq__` compares by `RoleId`, and
`RegisterIdentity` still builds a throwaway `Role` object per
self-registration — so a self-registered identity's own "Student" role
and the catalog's "Student" row (looked up by *name* through the new
endpoints) are different ids that just happen to share a name. Revoking
a self-registered Student's role through the new endpoint is,
concretely, a silent no-op right now, not an actual revoke — proven in
this session's own test suite, not just reasoned about abstractly. The
instinct when hitting this mid-batch was to fix it immediately (e.g.
make equality name-based, or have RegisterIdentity look up the catalog
inline) — resisted that, because that fix *is* Batch-39c, already
scoped and sequenced as its own step for exactly this reason. Patching
it inside 39b would have quietly expanded a scoped sub-batch into an
unscoped one, the same trap flagged generally back in Batch-38b's
entry. Documented instead, with a test that demonstrates the exact
behavior rather than just a comment asserting it — the difference
between "known and tracked" and "known but only in someone's head."

**Batch-39c closed the loop the same session.** The retrofit itself was
small — `RegisterIdentity` now calls `RoleRepository.find_by_name()`
before building a `Role`, and only constructs one on a miss — but the
interesting decision was find-or-create vs. find-or-fail. Find-or-fail
(raise if "Student" isn't already in the catalog) would have meant
self-registration silently breaking the moment the catalog was empty,
unless something seeded it first — a hidden dependency between two
capabilities that used to be fully independent. Find-or-create keeps
self-registration standalone: the first Student to ever register is
also the one who puts "Student" in the catalog, no separate seeding
step required. The test that mattered most here wasn't "does
registration still work" (unchanged from the caller's point of view) —
it was proving two *separate* registrations with the same role end up
holding the literal same `RoleId`, since that's the one thing this
whole batch existed to make true.

The pleasant surprise: Batch-39b's test suite already had a test
documenting the exact limitation this retrofit fixes
(`test_returns_409_when_revoking_the_last_role`, asserting 200 with a
comment explaining why it wasn't 409 yet). Flipping that same test to
assert 409 instead of writing a new one was a clean, concrete signal
that the fix actually landed — the kind of before/after pair that's
worth engineering for deliberately (write the limitation as a test, not
just a comment) the next time a sub-batch has to ship with a known gap.

**Batch-39d, closing the arc, same session.** Building the GUI surfaced
one thing the backend genuinely didn't have: a way to *see* the Role
catalog. Batch-39a's `RoleRepository.find_all()` existed from the start,
but nothing had ever called it over HTTP — Batch-39b's assign/revoke
endpoints only ever took a role *name* as free-text input, which is
fine for a backend test that already knows what it's asserting, but
useless for a dropdown a real Admin has to choose from without already
knowing every name in the catalog. `GET /roles` (`ListRoles`, thin,
same shape as `ListAllIdentities`) was the fix — a small addition, but
one that only became obvious once something outside a test was actually
trying to use the catalog. Worth remembering: a backend capability can
pass every test and still be missing the one read path a real UI turns
out to need — tests exercise what you already thought to assert, not
what a person clicking through the actual screen will reach for first.

This closes the whole Batch-39a–39d arc: a Role catalog with a real
home (39a), the use cases and endpoints to assign/revoke against it
(39b), self-registration retrofitted to share it instead of duplicating
per registration (39c), and a GUI on top of all of it (39d). It's also
the close of the much longer thread that started this whole stretch of
sessions — Prashant's original ask, "review all pending Identity
Domain... once done we can move to next Knowledge Domain." Next session
starts the Knowledge Domain.

---

## Session 46 — 2026-08-10 — Batch-38b: cover vs. contain, and a rework mid-flight

Started as a small, additive step on top of Batch-38a — four badge
colors, a CSS-only starfield on two pages. Ended up being rebuilt twice
based on real feedback, which is worth walking through because each
round taught something different.

Round one (CSS-only starfield, `.hero` wrapper on welcome/login only)
got direct feedback: use a real image, on *every* page, full-page not a
band. The interesting design move there wasn't the image swap itself —
it was moving the background from a per-page wrapper class to `body`
itself. A per-page `.hero` component only ever covers the pages someone
remembers to add it to (exactly how `/register` got missed the first
time — Prashant's own bug report). A global `body` rule can't be
forgotten per-page, because there's no per-page decision left to make.
When a piece of styling is meant to be universal, putting it at the most
global point it can be true at removes an entire class of "forgot this
one" bugs, not just fixes the one that already happened.

Round two was `background-size: cover` vs. `contain` — a real CSS
subtlety, not a mistake. `cover` scales an image up just enough to fill
its container completely, cropping whatever overflows; `contain` scales
it down to fit entirely inside, letterboxing the gaps. Both are "correct"
CSS, doing exactly what they're specified to do — the "bug" was picking
the one that doesn't match what "not fully displayed" meant to Prashant
(wanting the whole illustration visible, not filled-and-cropped). Worth
remembering generally: a background-sizing choice isn't really a single
right answer, it's a tradeoff between "always fill the space" (cover,
crops content) and "always show everything" (contain, leaves gaps) —
picking one silently assumes which tradeoff the other person wants.

Also had a real process hiccup this session: renaming Batch-38b (backend
work) to cover this visual polish instead, and pushing the backend step
to Batch-38c, caused a legitimate mix-up later about where the backend
work had gone — Prashant asked where it was, reasonably, since the
label had moved. Worth remembering: renaming a batch mid-stream is fine,
but the rename itself needs to be stated clearly enough to stick, not
just mentioned once in passing before diving into the new work.

Also, a real environment limitation surfaced honestly rather than worked
around: no shell or binary-file-write access this session meant the
actual image file had to be placed by Prashant directly rather than
copied in — noted plainly rather than pretended away.

Next: Batch-38c, the backend capability Batch-37 already proved is
missing — no way to find a DEACTIVATED identity through the API at all.

---

## Session 45 — 2026-08-10 — Batch-38a: the app finally has a stylesheet

Every screen before this session rendered on raw browser defaults —
there was no CSS anywhere in the project. Prashant's screenshots made
that concretely visible in a way "it needs styling" as an abstract
complaint never would have. The bigger decision wasn't the CSS itself,
though — it was resisting the temptation to build "nicer GUI with
navbar, role-aware dashboards, and future mindset" as one large batch.
Split into three steps instead (design shell, backend capability,
admin screen), each independently reviewable — the same batch discipline
this whole project has followed since Batch-01, just applied to a
request that arrived pre-bundled as one ask.

One design decision worth remembering: centralizing "who is the current
user" into a single shared store (`current-identity.svelte.ts`) rather
than letting Nav do its own GET /me call alongside whatever each page
already did. Before this, only `/me` knew the caller's identity; adding
a nav bar that also needs to know it (to decide whether to show
"Pending approvals") could easily have meant a second, redundant fetch
on every single page load just to render a nav bar. One shared store,
loaded once by the root layout, let both Nav and the pages that used to
fetch independently (`/me`, `/change-password`) read the same data
instead. A concrete example of a common pattern: adding a new UI
element that needs data an existing page already fetches is often better
solved by promoting that fetch to a shared, higher-level place than by
duplicating it.

One subtlety that would have been an easy bug to ship: SvelteKit's root
layout only runs its own `onMount` once, when the app first loads — it
does *not* re-run on every client-side navigation. So a successful login
(which changes the token) wouldn't have been reflected in Nav until the
next full page reload, without an explicit `refreshCurrentIdentity()`
call right after `setToken()` in the login page itself. The general
shape of the bug: shared state that's only refreshed on mount can go
stale the moment something changes it from *outside* the component that
owns the mount — the fix is always an explicit refresh call at the
point of change, not a hope that reactivity will somehow notice on its
own.

Immediate feedback after review, folded into the next batch rather than
this one: color-coded status badges, and astronomy-themed background
imagery on the welcome/login pages — both purely visual, both bumping
the "list all identities" backend work (needed for the actual admin
screen) one batch later.

---

## Session 44 — 2026-08-10 — Batch-37: building the capability is the easy half

`DeleteIdentity` itself came together cleanly — the state-machine
discussion from Batch-35 had already done the hard thinking, so this
batch was mostly mechanical: a port method, two adapter implementations,
a use case with one guard, an endpoint, tests at each layer. Following
the exact pattern every prior use case already established made this
one of the fastest batches in the project so far.

The real lesson came from trying to *use* it afterward, not from writing
it. Prashant went to actually delete a rejected test identity and hit a
wall that had nothing to do with the code just written: there was no way
to find that identity's id. `/pending` only shows still-pending
identities; once something's `DEACTIVATED`, no endpoint can locate it
except by id — which is exactly the thing missing. This is worth
remembering as a general pattern: a capability can be fully correct
(delete works, is guarded correctly, is tested at every layer) and still
be practically unusable, because *using* it depends on a different
capability (finding the thing to act on) that nobody built yet. Code
review from the inside — reading the diff, checking the tests — doesn't
catch this kind of gap. Only trying to actually do the task end to end,
as a user would, surfaces it.

The interim fix (query Postgres directly for the id) isn't a hack to be
embarrassed about — it's an honest acknowledgment that the GUI/API
surface isn't finished yet, using the one tool that's always available
underneath any of this: the database itself still has the answer, even
when nothing built on top of it exposes it yet.

One open thread, deliberately left open rather than assumed away:
Prashant reported the Postgres volume appearing empty after a rebuild,
which shouldn't happen given Batch-29's named-volume fix. Not
reproduced or explained yet — worth chasing if it happens again, not
worth guessing at from a single unconfirmed report.

One batch left in this Identity Domain review: the admin GUI itself,
which now has a clearer spec than it would have otherwise — "list all
identities, not just pending ones" wasn't obviously necessary until
this session showed exactly why.

---

## Session 43 — 2026-08-10 — Batch-36: a passing test can be wrong

Small, mechanical-sounding change — split one generic error message into
three specific ones — but it turned up a good lesson about test
maintenance along the way.

While adding new tests for the three new messages, a grep for the old
generic text ("Only active identities can log in") turned up two
*existing* tests in `test_identity_validation.py` that pinned that exact
string for both the pending and the deactivated cases. If those had
been left alone, they'd have kept passing right up until this change —
but "kept passing" would have meant "confirms behavior that no longer
exists," not "confirms behavior is correct." A green test suite after
this change would have been misleading without checking those two
specifically.

The general lesson: changing an error message's *text* (not just adding
a case) is a different kind of change than adding new behavior, and
needs a different kind of check — not "does my new test pass" but "does
a search for the old string turn up anything that will now silently
lie." `pytest.raises(..., match=...)` is exactly the pattern that makes
this risk real: it's precise (good — it actually verifies the message,
not just the exception type) but that same precision means a stale
match string doesn't fail, it just quietly stops meaning what it looks
like it means.

Two batches left before this Identity Domain review closes for good:
DeleteIdentity itself, then the admin screen to actually use it from.

---

## Session 42 — 2026-08-10 — Batch-35: rejecting someone is easy, the aftermath isn't

The button itself was trivial — "Reject" just calls the same deactivate
endpoint activate's sibling already used, since `Identity.deactivate()`
has always worked from any status. What made this session worth writing
up wasn't the button, it was what Prashant found immediately after
using it for real: a rejected person couldn't re-register with the same
email, saw the exact same unhelpful login error a still-pending person
sees, and had no way back into the system short of someone editing the
database by hand.

None of that showed up from reading the code in isolation — `deactivate`
working from "any status" reads as a nice, permissive design choice
right up until "any status" includes a status nothing else was built to
recover from. That's a pattern worth remembering generally: a
permissive guard (or the *absence* of a guard) on one operation can
quietly create a dead end somewhere else in the system, and the only
way that surfaces is by actually walking the full lifecycle a real
record can go through, not by checking each operation in isolation.

Rather than patch the symptom (e.g. just weaken the email-uniqueness
check), the discussion went to the state machine itself: what states
should exist, which transitions should be legal, and specifically —
since Prashant asked directly for this — which states a *destructive*
operation like delete should ever be reachable from. The answer that
fell out was cleaner than expected: delete only needs to be legal from
`PENDING_VERIFICATION`/`DEACTIVATED`, and that's not an arbitrary rule
bolted on top — it's already true of the existing graph, because
`LOCKED → DEACTIVATED` was already a legal move (deactivate's
no-precondition design, again) before delete ever entered the picture.
Every path to deletion was already forced through deactivation first.
Good state machines tend to have that property: a new rule you need
often turns out to already be implied by the rules you have, if you draw
the whole graph instead of reasoning about one transition at a time.

Also worth remembering: `DEACTIVATED → ACTIVE` (reactivating someone)
has been a legal call since the aggregate was first written — only
`LOCKED` ever blocked `activate()`. "Admin can un-reject someone" turned
out to need zero backend work at all, just a screen that can reach an
identity `/pending` no longer shows.

Three follow-up batches queued from this: per-status login messages,
a real `delete()` capability (the repository port's docstring literally
predicted this — "added when a real use case needs it, not
speculatively"), and the admin screen to use both from. Kept separate
from Batch-35 itself on purpose — a materially bigger scope than "add a
button," same reasoning that's kept every batch in this project
deliberately narrow.

---

## Session 41 — 2026-08-10 — Batch-34: the same 401 can mean two different things

Smaller batch, but the one design decision in it is worth keeping: the
change-password page deliberately does *not* use `authedFetch` for its
actual submit, even though every other protected page in this project
uses it as the default way to call the API.

The reason is that `change_password`'s endpoint is intentionally left
open (no bearer-token requirement) — a correct current password already
proves who you are, so requiring a session token on top of that would be
redundant, a decision made back when that endpoint was first built. The
consequence, only visible now that a real form exists: a 401 from this
one endpoint means something different than a 401 from everywhere else.
Everywhere else, 401 means "your session token is invalid or expired" —
exactly what `authedFetch` is built to catch, clearing the token and
sending the caller back to `/login`. From change-password, a 401 means
`CurrentPasswordIncorrectError` — the caller is very much still logged
in, they just typo'd their old password. Routing that through
`authedFetch` would have silently logged someone out for typing their
password wrong, which is a genuinely bad, confusing failure mode a user
would have no way to understand from the screen alone.

The fix was small (use plain `apiFetch` for that one call instead), but
the general lesson is worth carrying forward: a shared helper that
interprets a status code is only safe to reuse where that status code
actually means the same thing everywhere. `authedFetch`'s 401-handling
is correct for every endpoint that *requires* a token — it stopped being
correct the moment an endpoint used 401 for something else entirely. Any
future endpoint with unconventional status-code semantics deserves the
same check before wiring it up through the same shared client.

One batch left (reject action on the pending-approvals page) before this
Identity Domain review closes out and the Knowledge Domain starts.

---

## Session 40 — 2026-08-09 — Batch-33 (+33b): the register page, and what it uncovered

Started from a good instinct Prashant had: rather than just fixing the
missing `/register` page, step back and review the *whole* Identity
Domain — backend and frontend both — before declaring it done and
moving to the Knowledge Domain. That review was worth doing: the backend
turned out to be genuinely complete (nine use cases, nine endpoints, all
correctly gated), but three real GUI gaps existed (register,
change-password, an admin reject action) alongside one honestly-bigger
deferred feature (real Role management) that's better tracked than
rushed. Splitting those into their own batches, and explicitly leaving
Role management out of this pass, kept "close out Identity Domain" from
quietly turning into "also build a mini RBAC system this session."

The register page itself was mechanical — same `apiFetch`/error-message
pattern `/login` already established, one new wrinkle being *not*
auto-logging in after a successful signup, since a self-registered
identity is always `PENDING_VERIFICATION` and would just fail the very
login it triggered. Redirecting to `/login?registered=1` with an
explanatory message beats letting that predictable failure surface as a
confusing error on a screen the person just typed into.

The more interesting moment came from Prashant's own verification pass,
not from planning: after registering and getting approved, they noticed
a Student saw a "Pending approvals" link on `/me` — a link that only
ever leads to a permission-denied message for anyone who isn't an Admin.
Nothing was insecure (`require_admin` on `GET /pending` already blocked
it), but it's exactly the kind of gap that only shows up by actually
using the thing, not by reading the code. The root cause traced back to
a real, deliberate Batch-23b decision — `GET /me`'s response never
included `roles`, on the theory that "role isn't every caller's
business." That reasoning wasn't wrong, it was just incomplete: it never
distinguished between exposing *your own* roles (needed for a client to
make sane UI decisions about itself) and exposing *someone else's*
(what `require_admin` on `/pending` actually needs to keep gated). Once
that distinction was named, the fix was small — add `roles` to
`IdentityResponseSchema`, keep `PendingIdentityResponseSchema` as the
separate schema it already was, and let the two docstrings explain why
having the same field name in both is fine.

Worth remembering as a general pattern, not just an Identity-specific
fix: "should the API expose X" often isn't really one question — it's
"expose X to whom, resolved how." A resource can legitimately return
different information about the *caller* than it returns about *other*
entities of the same type, and that's not an inconsistency to paper
over, it's usually the actual authorization model made explicit.

Two more small Identity Domain batches left (change-password page,
reject action) before the Knowledge Domain review checkpoint closes out
for real.

---

## Session 39 — 2026-08-09 — Batch-32: dev mode without the rebuild tax

Direct response to Prashant flagging the real cost of Batch-30/31's
deliberately simple approach: rebuilding an image for every code change
burns real time and CPU, and there was no reason to keep paying that
once the "does this run as a packaged image at all" question was
already answered. Discussed two shapes for the fix before building
either: edit `docker-compose.yml` in place (simpler, one file, but
throws away the verified immutable-build path), or a separate
`docker-compose.override.yml` overlay (two files, but Compose merges it
in automatically and both modes stay available). Went with the overlay
— it's the standard Compose pattern for exactly this split, and it
meant Batch-30/31's actual achievement (proving a real built image
works) didn't have to be sacrificed to get a fast edit loop back.

The mechanism worth remembering: Compose has exactly one piece of
implicit file-discovery behavior. Running `docker compose ...` with no
`-f` flag doesn't just read `docker-compose.yml` — it also looks for a
file with the literal name `docker-compose.override.yml` next to it and
auto-merges it in if found. That's the only filename Compose treats
this way; anything else needs an explicit `-f`. So the "which mode am I
in" question isn't about different content per se, it's about whether
that one auto-discovered file is allowed to participate — `-f
docker-compose.yml` (naming exactly one file) opts out of the
auto-merge and gets the base definition alone.

Bind mounts are the actual reload mechanism: they replace a directory's
contents *inside the running container* with the host's live directory,
at the same path the Dockerfile's COPY had already put a snapshot of at
build time. Nothing about the image changes — only what a container
started from it can see once it's running. That's why a rebuild is
still needed sometimes (a new dependency in pyproject.toml or
package.json isn't on disk anywhere the container can bind-mount to; it
only exists once `uv sync`/`npm ci` actually runs during a build) but
never for an ordinary source edit.

The web app's case needed one extra move beyond a bind mount: its final
Docker image is deliberately minimal (just `node` + built output, no
Vite installed), so there's no dev server in that image to reload. Fix
was targeting the earlier `build` *stage* of the same multi-stage
Dockerfile instead — the one that already has `npm ci`'s full toolchain
— via Compose's `build.target`. Also needed an anonymous volume over
`node_modules/` specifically, so the bind mount (host files) doesn't
silently replace the container's own `npm ci`'d `node_modules/` with a
possibly-mismatched host copy — a classic, well-known Docker+Node
gotcha, not something specific to this project.

Verified live: watched `docker compose logs -f api` while editing
`apps/api/main.py` — WatchFiles caught the change and uvicorn restarted
itself, no rebuild. Same for web — HMR update fired directly in the
Vite log, no restart needed at all for that one.

Dockerization work is now genuinely finished — packaged, and fast to
iterate on. Next up: the Knowledge Domain, the first real test of
whether the DDD patterns learned on Identity actually generalize to a
second bounded context.

---

## Session 38 — 2026-08-09 — Batch-31: the whole stack runs on `docker compose up`

Closed out the Dockerization initiative that started at Batch-28's
close — Postgres (29), API (30), and now the web app all run as Compose
services. `docker compose up -d --build` alone gets the entire project
running, which was the actual point of this three-batch detour from the
DDD backend work.

The one build-time wrinkle here that Batch-30 didn't have to deal with:
`adapter-auto`, SvelteKit's scaffold default, has no idea what a plain
Docker container is. It works by sniffing env vars that Vercel, Netlify,
and Cloudflare set on *their* build servers — none of which exist here —
so it fails the build with an unhelpful "could not detect a supported
production environment" instead of just doing nothing useful. Swapping
to `adapter-node` fixed it: rather than targeting a platform, it just
emits a plain standalone Node server (`build/`, run with `node build`).
That's a good reminder that "auto" adapters/config in general are a
convenience for a specific set of known environments, not universal —
worth checking what they actually detect before assuming they'll work
somewhere new.

The more interesting design question was `PUBLIC_API_BASE_URL`, and it's
worth contrasting directly with Batch-30's `PERSISTENCE__HOST`
adjustment, because they look like the same problem and aren't.
`PERSISTENCE__HOST` had to become `postgres` inside the `api` container
because that connection is container-to-container — the API process
itself, running inside Docker's network, needs Docker's internal DNS to
find Postgres. `PUBLIC_API_BASE_URL`, by contrast, never got touched —
it's still `http://localhost:8000`, same as local dev — because that
request is made by JavaScript running in the *user's browser*, on the
host machine, hitting the api container's port exactly as published to
the host. The browser was never inside the Docker network to begin
with, so there was nothing to redirect. Same surface-level question
("does this URL need a Docker service name?"), opposite answer,
depending on which side of the container boundary the code issuing the
request actually runs on.

Also worth remembering: `PUBLIC_API_BASE_URL` is read at *build* time
(baked into the client bundle by `vite build` via `$env/static/public`),
not at container start — which is why `Dockerfile.web` needs
`apps/web/.env` copied into the build stage, and why `.dockerignore`'s
blanket `.env`/`.env.*` exclusion had to be narrowed to just the repo
root. A stray env-file exclusion pattern that was perfectly correct for
Batch-30's needs turned out to be too broad once a second app joined the
same build context.

Confirmed the :3000/:8000 split concretely when Prashant asked about it
directly after verifying: `curl localhost:3000/health` returns
SvelteKit's own rendered 404 *page* (HTML, since `/health` isn't a route
under `apps/web/src/routes/` and this server renders a page for every
path), while `curl localhost:8000/health` returns FastAPI's JSON. Not a
bug in either — a clean illustration of the actual division of labor:
:3000 serves the UI a browser loads, :8000 serves the JSON data that
UI's own JavaScript then fetches.

Dockerization is done — full stack, single command. Next session picks
a new direction: back to the DDD backend work, or a Docker dev-
experience pass (live-reload was deferred at both Batch-30 and 31) —
undecided, revisit before starting.

---

## Session 37 — 2026-08-09 — Batch-30: the API joins Postgres in Compose

Straight continuation of Batch-29's momentum — Prashant wanted to keep
going on Dockerization rather than stop at just Postgres. This step
surfaced the one genuinely tricky question containerizing any service
that talks to another container raises: what does "localhost" even mean
anymore? On the host, `PERSISTENCE__HOST=localhost` is correct — uv run
uvicorn connects to Postgres through its published port. Put the API
*inside* a container, and "localhost" suddenly means the API container
itself, not Postgres — Docker's internal DNS resolves the Postgres
*service name* instead. This isn't a special case to special-case away;
it's a real, permanent fact about container networking that the compose
file has to encode somewhere.

The design question was where that encoding should live without
undermining the "config belongs only in .env" rule Batch-29 had just
finished extending to Compose. Landed on `env_file: .env` (loads
everything — the api container gets the full settings surface, same as
running locally) plus exactly one `environment:` override,
`PERSISTENCE__HOST: postgres`, with a comment explaining why. Not a
violation of "one source of truth" — it's the one value that's
genuinely, permanently different depending on *where* the code runs,
which is a different kind of fact than "a developer forgot to update
two copies of the same setting."

Also worth remembering for later: `Dockerfile.api` deliberately doesn't
support live-reload — editing code means rebuilding the image, not just
saving a file. That's a real regression from the local `--reload`
workflow, named explicitly as a deferred improvement rather than pretended
away. The honest reason it's fine for now: this batch's job was proving
the API *can* run in Docker Compose at all, not making Docker into a
pleasant daily edit loop — those are different problems, and conflating
them would have made this batch much bigger for no clear payoff yet.

Verified by curling the container directly (`http://localhost:8000/health`
returning `{"status":"ok"}` from the *containerized* API, not a local
`uv run`) — proof the whole chain (build, `env_file`, the `PERSISTENCE__HOST`
override, `depends_on: service_healthy`) actually works, not just that
the compose file parses.

Postgres and the API are both in Compose now; the web app is the one
piece left before `docker compose up -d` alone starts everything.

---

## Session 36 — 2026-08-09 — Batch-29: Postgres finally persists

Same session as Batch-28's Docker pivot, continued straight through —
Prashant wanted to start the Dockerization work immediately rather than
wait for "next session." First step, per the plan: find out exactly how
Postgres was actually being run before designing anything. The answer
confirmed the suspicion outright — `docker run -d -p 5432:5432 -e
POSTGRES_PASSWORD=postgres -e POSTGRES_DB=astrolearn postgres`, no `-v`
anywhere. That one missing flag is the entire root cause of the
`relation "identities" does not exist` incident from several sessions
back — not a fluke, not a Postgres bug, just a container with nowhere
to put its data that survives being recreated.

`docker-compose.yml` fixes it with a named volume, but the more
interesting design decision was where credentials should live.
Hardcoding `POSTGRES_PASSWORD: postgres` directly into the compose file
would have duplicated what's already in `.env` as
`PERSISTENCE__PASSWORD` — exactly the kind of drift CLAUDE.md's own rule
already warns against on the Python side ("config that can change
belongs only in `.env`, never duplicated as a hardcoded fallback").
Turns out Compose already has the mechanism for this: it auto-reads a
`.env` file sitting next to the compose file for `${VAR}` substitution,
no extra `env_file:` directive needed. So `docker-compose.yml` never
hardcodes a single credential — it pulls `${PERSISTENCE__USERNAME}`,
`${PERSISTENCE__PASSWORD}`, `${PERSISTENCE__DATABASE}`, and
`${PERSISTENCE__PORT}` straight from the same `.env` the app itself
reads. One source of truth, extended to a second consumer, not two
sources that happen to agree today and drift tomorrow.

Also added a `pg_isready` healthcheck even though nothing in this
Compose file depends on it yet — cheap to add now, and exactly the shape
a future `api` service will need (`depends_on: postgres: condition:
service_healthy`, since "Postgres accepted a TCP connection" and
"Postgres is ready to actually serve queries" are genuinely different
moments during startup).

The real test wasn't "does `docker compose up -d` work" — it was proving
the actual fix. `docker compose restart postgres` followed by `pytest`
passing again without touching migrations or the seeded Admin is the
first time this project's Postgres data has survived a restart at all.
`docker ps` showing `(healthy)` confirmed the healthcheck itself works,
not just that the container is running.

Scope stayed deliberately narrow — Postgres only. The API and web app
join Compose in later batches, same one-piece-at-a-time discipline this
whole project has followed from Batch-01 onward, even for infrastructure
work that isn't code in the usual sense.

---

## Session 35 — 2026-08-09 — Batch-28: pending-approval screen, and a Docker pivot

The screen Batch-24 and Batch-25 existed to support finally got built:
`/pending` lists everyone waiting for approval, with an Activate button
per row. The main design decision was where the "attach the token,
react to a dead one" logic should live — Batch-27's `/me` page had it
written inline, and this page needed the identical thing, so rather than
copy-paste it a second time it got extracted into `authedFetch()`. The
one thing that stayed *out* of that shared helper on purpose: a 403.
A 401 always means the same thing everywhere ("this token is dead, go
log in again"), but a 403 means "you're logged in, just not allowed
here" — and what a page should *do* with that varies (this page shows an
in-page message; a different page might do something else), so that
stayed the caller's decision rather than being baked into the shared
helper.

Also hit a real `eslint-plugin-svelte` rule for the first time —
`svelte/no-navigation-without-resolve` — which turned out to be a good
one to run into rather than suppress: SvelteKit's `resolve()` (from
`$app/paths`) type-checks that a route id actually exists at compile
time and correctly handles a configured base path, so a raw string like
`goto('/login')` is a real, if minor, foot-gun `resolve('/login')`
closes. Fixed across all four places it showed up.

Bigger-picture: Prashant flagged that Postgres is currently just a bare
`docker run` with no persistent volume — which is exactly why its data
got wiped once earlier this project (the `relation "identities" does
not exist` incident, several sessions back). Rather than patch that one
flag, the actual ask is bigger: put the *whole* stack — Postgres, the
FastAPI backend, the SvelteKit frontend — behind Docker Compose, so
"start everything" becomes one command that also happens to fix the
data-loss problem as a side effect. This reframes `scripts/run_
uvicorn_and_web.py` (Batch-27's answer to the same "one command" goal,
just for local processes) as a stepping stone rather than the final
answer. Not scoped into a batch yet — next session starts with
understanding the current Postgres command in actual use, then building
the compose file up incrementally, same one-piece-at-a-time discipline
as everything else in this project rather than one big Docker batch.

---

## Session 34 — 2026-08-09 — Batch-27: the first real round trip

The GUI stopped being a scaffold today — `/login` calls the real API and
`/me` proves the token it gets back actually works. Getting there
surfaced a piece of plumbing the backend never needed until now: CORS.
Every backend batch so far only ever had to satisfy `pytest`'s
`TestClient` or a script talking to it directly — nothing enforces
same-origin policy there. A real browser does, the instant `apps/web`
(port 5173) tries to call `apps/api` (port 8000), so `CORSMiddleware`
had to land as part of this batch, not a later "polish" pass — it's not
optional plumbing, it's the thing that makes the rest of the batch even
reachable.

Landed on `CorsSettings.allowed_origins` having a *default*
(`http://localhost:5173`), unlike `AuthSettings.secret_key`'s "must fail
loudly if missing." Prashant asked about this directly — good
catch to double check, since the project has an explicit rule against
hardcoded fallbacks drifting from `.env.example`. The distinction that
actually matters: a missing signing secret is a security hole waiting to
happen (better to crash than guess), while a missing CORS origin just
means "no browser client configured yet," which was already true before
`CorsSettings` existed at all. Same category as `AuthSettings.algorithm`
already defaulting to `"HS256"` — a sensible convenience default, not a
secret, and still fully overridable via `.env` either way.

Three real debugging stops, each teaching something about how far
"working code" is from "working environment": the login page 500'd
before the form even rendered, because `apps/web/.env` didn't exist yet
— `$env/static/public` throws at server-render time on a missing
required var, and SvelteKit's dev-mode error page hides the real
message from the browser (it's in the terminal, not the page). Then
`npm run test`'s browser-backed suite failed twice in a row for two
*different* reasons that looked similar at first glance: first, the
Playwright Chromium binary itself was never downloaded (`npx playwright
install chromium`); then, once that worked, the binary launched but
immediately crashed on a missing OS shared library (`libnspr4.so`) —
Playwright ships the browser binary but not the underlying Linux
libraries it links against, which apt normally provides on a desktop
but a minimal WSL Ubuntu doesn't have by default (`sudo npx playwright
install-deps chromium` pulls those in). Three different failure classes
— missing app config, missing tool download, missing OS package — that
all happen to show up as "the tests don't pass," worth keeping distinct
when diagnosing rather than treating as one generic "something's wrong."

Closed with a real quality-of-life addition: `scripts/run_uvicorn_and_web.py`,
a launcher that starts both dev servers together with labeled,
interleaved output, Ctrl+C stops both. Explicitly *not* folded into
`scripts/verify.py`'s suite — that suite's contract is "every step runs
and returns pass/fail," and a dev server never returns on its own, so
it would hang the whole suite forever on that one step. Same reasoning
`verify_identity_vertical.py` already carries for staying out of that
suite; this is a second, clean example of the same architectural
boundary (checks vs. long-running processes), not a new rule.

Verified end to end: real browser login against the seeded Admin,
landing on `/me` with real data from Postgres through FastAPI through
`fetch`. `pytest` (450 passed), `npm run test` (11 passed), and the full
`scripts.verify` suite all green.

---

## Session 33 — 2026-08-09 — Batch-26: SvelteKit scaffold, and a Python-vs-Node detour

The GUI phase officially starts. Before touching Svelte at all, spent
real time on a question worth having answered once and remembered:
why does `npm install` never need anything like `uv`'s `.venv`? Python's
default is a single global `site-packages` per interpreter, so isolating
a project's dependencies is opt-in work (create a venv, activate it,
`uv run` into it). Node's module resolution walks up the directory tree
looking for a folder literally named `node_modules` before ever checking
anywhere global — so `npm install`, run inside a project folder,
produces isolation automatically, with no activation step. Same
underlying need (per-project dependency isolation), solved by two
genuinely different mechanisms, not just two different command names.

Local environment needed a stop before any of that mattered: no `npm`/
`npx` at all in WSL. `apt install npm` got a *usable* Node (v22.22.1,
comfortably above SvelteKit's floor), so no need to reach for `nvm` this
time — flagged as the fallback if a future machine's `apt` Node turns
out too old, but not worth the extra tool today.

Scaffolded `apps/web/` with `npx sv create` — the current CLI (`npm
create svelte` is deprecated as of sometime this year). Add-on choices
mirrored the backend's own logic rather than defaults: `prettier` +
`eslint` because the Python side already holds itself to ruff/mypy
discipline, so the frontend should too; `vitest` added even though
nothing exists to test yet, on the theory that retrofitting tests later
is more friction than including the tool now. Explicitly skipped
`drizzle` and `better-auth` for an architectural reason, not just "not
needed yet" — both would give the SvelteKit app its own direct line to
a database or its own session/auth logic, which would quietly create a
second path into the system alongside the FastAPI API. The whole point
of the backend's layering (Batch-23's `JwtTokenService`, the repository
ports, all of it) is that there's exactly one way in. A frontend-side
ORM or auth library would undermine that, not complement it.

Confirmed working end to end: `npm install`, `npm run dev`, welcome page
rendered at `localhost:5173`. Nothing built yet on purpose — this batch
was entirely about proving the toolchain, the same discipline every
backend batch has followed (learn → design → code → test → checkpoint,
never skipping ahead). First real screen — a login page — is next.

---

## Session 32 — 2026-08-09 — Batch-25: the pending queue becomes visible

Straight continuation: "Lets move to Batch-25." Batch-24 built the gate
(`require_admin`) and the person who can pass it (`seed_admin.py`), but
gave that Admin nothing to actually *do* — activate/lock/deactivate all
still need an id handed to them from somewhere. Today built that
somewhere: `GET /identities/pending`.

The interesting design question was where role visibility belongs.
`IdentityResponseSchema` has stayed deliberately role-less since it was
first built — role isn't every caller's business, and `GET /me` or a
registration response has no reason to leak it. But Batch-23b's own
"known gap" note (written back when the self-serve role feature landed)
flagged this exact moment: an Admin reviewing a signup has nothing to
approve or reject against without seeing what was claimed. Rather than
bolt a `roles` field onto the general-purpose schema and have it show up
everywhere, this endpoint got its own `PendingIdentityResponseSchema` —
role visibility is the entire point of *this* response, not an
afterthought on a shared one.

On the domain side, `IdentityRepository`'s docstring used to boast about
having "only three operations, deliberately." That framing had to go —
Batch-25 needed a fourth, `find_by_status()`. Kept the naming general
(a status filter, not `find_pending()` specifically) since the same
query shape is obviously reusable for a future "list locked identities"
view, while still being honest that it only exists now because a real
use case (`ListPendingIdentities`) needs it today — the port's own "not
speculative" rule stayed intact, just the operation count changed.
`ListPendingIdentities` itself is the first use case in the codebase
with no request object at all: every other use case takes some kind of
caller input, but "give me everyone PENDING_VERIFICATION" needs nothing
— the status being filtered on is the use case's fixed concern, not a
parameter a caller should ever get to vary.

One easy-to-miss detail: `find_by_status` returns oldest-`created_at`
first, both in the real SQLAlchemy adapter (`ORDER BY created_at ASC`)
and the in-memory test fake (sorted equivalently) — so whoever has been
waiting longest for approval naturally surfaces first, instead of an
unspecified ordering that happens to follow insertion order today and
silently stops tomorrow.

With this, the Identity vertical now has everything a first real GUI
screen needs end to end: register, log in, see your own identity, and —
for an Admin — see who's waiting and (via the existing activate
endpoint) approve them. That's the trigger for the SvelteKit kickoff
next.

---

## Session 31 — 2026-08-08 — Batch-24: an Admin finally exists

Straight continuation of Session 30's roadmap: "Lets move to Batch-24."
Up to now every endpoint that mutates or exposes another identity's
state — activate, deactivate, lock, unlock, and the id-based details
lookup — was reachable by *anyone* who could reach the API at all,
because there was no concept of "this caller specifically is allowed to
do this," only "this caller is a valid identity" (Batch-23). Today closed
that gap.

Two pieces had to exist before "Admin-only" meant anything: an Admin
identity that can actually exist, and a dependency that checks for one.
The first is `scripts/seed_admin.py` — deliberately outside the HTTP
layer entirely, building an `Identity` straight through the domain
(`Identity.create()` then `.activate()` immediately, since there's no
Admin yet to approve the first one) and reading its credentials from
plain environment variables rather than `ApplicationSettings`, so this
one-off script doesn't force every other test and script to suddenly
need a new required setting the way `AUTH__SECRET_KEY` did in Batch-23.
The second is `require_admin` in `apps/api/dependencies.py`, layered on
top of `get_current_identity`: resolve who's calling, then check for the
"Admin" role. The interesting design decision was the status code — 403,
not 401. `get_current_identity` deliberately collapses three different
failure reasons into one generic 401, because telling an attacker *which*
part of their forged token was wrong would help them refine it. None of
that applies here: by the time `require_admin` runs, the caller has
already proven exactly who they are with a valid token. Hiding "you're
just not allowed" behind "who are you" would be actively confusing, not
protective — so this is a real, distinct 403.

Five endpoints got `dependencies=[Depends(require_admin)]`: activate,
deactivate, lock, unlock, and `GET /{identity_id}`. That last one is the
one worth pausing on — it closes a gap Batch-21 flagged explicitly in its
own docstring ("any caller who knows or guesses a valid identity id can
fetch that identity's details") and just left open, on purpose, because
there was nothing to enforce it with yet. Today there is. `GET /me`
stays open (it needs no role — it's about *your own* identity, resolved
from your token, not a path parameter), same for register and
authenticate. `change-password` also stays open for now — a deliberate,
documented judgment call, not an oversight — since it already demands
the current password as its own proof-of-identity; making it
self-or-admin-only is real future work, flagged in MASTER_PROGRESS.md
rather than silently done.

The test fallout was the bulk of the actual work: every existing test
that called `/activate` (directly or through a `_register_and_activate`-
style helper) suddenly needed a real bearer token belonging to an Admin.
Rather than minting one directly with `JwtTokenService` in each test, the
new `admin_token` fixture creates an Admin identity the same way
`seed_admin.py` does and then logs in through the *real*
`POST /identities/authenticate` endpoint — so the fixture is also,
incidentally, a standing proof that a seeded Admin can actually log in,
not just that the row exists. New tests were added per protected
endpoint for the two distinct failure shapes: no token at all (401) and
a valid-but-non-admin token (403) — the latter matters because it's the
only thing that actually proves `require_admin`'s role check runs, as
opposed to just `get_current_identity` succeeding and nothing further
being checked.

---

## Session 30 — 2026-08-07 — .env drift fixed, JWT warnings fixed, self-serve roles

Cleaned up two loose ends from Batch-23 before moving on. First, a real
`.env` failure: `get_settings()` came back with every section except
`auth` missing, which turned out to be Prashant catching his own
mid-edit `.env` before it was fully restored — his actual file was
correct once shared in full. Used it as the reference to finally fix
`.env.example`'s long-standing drift (flat `APP_NAME`-style keys that
never matched `env_nested_delimiter="__"`, present since before this
session) — rewritten to match the real nested convention, including
Redis/MinIO/Qdrant sections that were incomplete. Second, 8
`InsecureKeyLengthWarning`s from PyJWT — fixed by lengthening the
literal test secret keys past 32 bytes, which is the actually-correct
practice, not a suppressed warning.

Then Prashant raised a real scalability question: how does this support
Parent/Teacher later, not just Student? Turned out `ActorType` was
already caller-supplied, but the *role* (Student/Teacher/Parent/Admin —
a different concept entirely) was hardcoded in `RegisterIdentity` this
whole time. Letting self-registration freely choose a role would reopen
the exact hole the Admin-approval decision just closed — anyone could
register as "Admin" directly. Landed on a safe subset: Student, Parent,
and Teacher are self-selectable (defaulting to Student, unchanged
behavior for every existing caller); Admin never is. Enforced twice,
deliberately not redundantly: a `SelfServeRole` enum at the API schema
boundary (fast 422, keeps bad values out of the OpenAPI docs entirely),
and a `SELF_SERVE_ROLES` allow-list inside `RegisterIdentity` itself
(the actual enforcement, reachable by anything that calls the use case,
not just this API).

The interesting design question wasn't "how to validate a role" — it was
"who actually vets a claimed role like Teacher?" Answer: nobody does at
registration time. Every self-registered identity, whatever role it
claims, still lands in `PENDING_VERIFICATION` and needs an Admin to
activate it — that approval step *is* the vetting, not a separate check.
Which means Batch-25's pending-identities list has a new requirement
that wasn't obvious before this conversation: it needs to show the
requested role, or an Admin has nothing to actually evaluate when
deciding whether to approve someone claiming to be a Teacher.

---

## Session 29 — 2026-08-07 — GUI direction settled, and Batch-23: real sessions

Long planning conversation before any code this session. Prashant's
instinct — self-registration plus Admin approval, no email verification
needed — turned out to be the right call once we actually checked: there
is no SMTP/email infrastructure anywhere in this project
(`infrastructure/config/settings.py` has no email section at all), so a
token-based email-verification flow (the original UC-002 plan) would
have meant building real email-sending infrastructure for a small local
app that doesn't need it. Admin-approval reuses `PENDING_VERIFICATION`
(already how `RegisterIdentity` works) and the already-built Activate
endpoint — the missing pieces are entirely about *authorization*, not
verification: proving who's calling, proving they're an Admin, and
giving an Admin something to approve. That expanded into three batches
(23/24/25) instead of one "finish Verify Identity" batch.

Frontend: settled on SvelteKit over React (which Prashant already knows
and didn't want to repeat), Solid.js (thinner ecosystem for the payoff),
and Vue (conceptually too close to React to teach much new) — a
genuinely different reactivity model was the deciding factor, not just
a different flavor of the same ideas.

Batch-23 built the session piece: `JwtTokenService` in
`infrastructure/security/`, deliberately *not* wired as a domain port —
the Identity domain has no business reason to know sessions exist, so
this is used directly by `apps/api/`, never by `domains/identity` or
`apps/identity`. Stateless JWTs, documented as a real tradeoff (can't
revoke before expiry) rather than pretending it's free. `authenticate`
now returns a token; `GET /identities/me` is the first endpoint that
actually requires one, resolved through a new `get_current_identity`
dependency.

Two real bugs caught during this batch, both before they shipped, not
after:
1. A module-level `HTTPException` singleton reused for every 401 would
   have had its `__cause__`/`__traceback__` mutated by concurrent
   requests — replaced with a factory function building a fresh
   exception each call.
2. A forged token's `sub` claim isn't guaranteed to be a valid UUID —
   `IdentityId.from_string()` would raise an uncaught `ValueError` on a
   malformed one, the exact same class of gap Batch-19 fixed for the
   `{identity_id}` path param, just reachable through a token payload
   this time instead of a URL. Caught and wrapped before it shipped.

**Breaking change worth remembering:** `ApplicationSettings` now has a
required `auth` section. Nothing — no script, no test, no API run —
works until `AUTH__SECRET_KEY` is set in the real `.env`. Documented
loudly in `MASTER_PROGRESS.md` rather than assuming it'll be noticed.

---

## Session 28 — 2026-08-07 — Batch-22: Change Password, closing out the Identity endpoint sweep

Last of the eight Identity use cases to get an HTTP endpoint. Nothing
architecturally new — the request schema follows the same asymmetric
pattern established for login (`current_password` isn't policy-checked
at the schema level, only `new_password` is, matching how a presented
credential and a set credential are different concerns), and every
exception this endpoint can raise was already mapped in `errors.py`
back in Batch-16. The success test is worth calling out on its own: it
doesn't just assert 200, it activates the identity afterward and proves
the *new* password logs in while the *old* one now gets a 401 — actually
exercising the behavior change, not just trusting the status code.

With this, every use case built under `apps/identity/` this whole
project — eight of them, across 22 batches — is reachable over HTTP.
Register, Authenticate, Activate, Deactivate, Lock, Unlock, Get Identity
Details, Change Password. What's left in Identity's own catalogue
(Verify Identity, Reset Password, Assign/Revoke Role) all need a
capability that doesn't exist yet (verification tokens, real Role
management) — genuinely separate pieces of work, not something to rush
into to "finish" this sweep. Story 04's Identity slice is functionally
done; next decision is where to point effort next.

---

## Session 27 — 2026-08-07 — Batch-21: Get Identity Details, and a gap made visible on purpose

Wired the first GET endpoint. Mechanically identical to every other
by-id endpoint (UUID path param, app-wide exception handler), but worth
noting for a different reason: `GetIdentityDetails`' own docstring, since
Batch-14, has flagged that UC-011's "caller must be authorized" rule has
nothing to enforce it — there's no authenticated-caller concept anywhere
in this codebase. That gap was inert while the use case was only
reachable from a script or pytest. The moment it became an HTTP GET
endpoint, it turned into something real: right now, anyone who knows or
can guess a UUID can fetch that identity's details, no auth required.

Deliberately not fixed here. Bolting on a fake "is authorized" check
with nothing behind it would be worse than leaving it explicit — it
would look like the gap was addressed when it wasn't. Documented directly
in the endpoint's own docstring instead, so it's visible to anyone
reading the code, not just buried in a much older batch's notes. Real
authorization (whatever that ends up meaning — API keys, sessions,
something else) is its own capability to design deliberately, not
something to fake as a side effect of wiring an unrelated endpoint.

---

## Session 26 — 2026-08-07 — Batch-20: three endpoints in one pass

Prashant asked to plan out the five remaining endpoints and group the
small ones together. Split into three batches: this one (Deactivate,
Lock, Unlock — all mechanically identical to Batch-19's Activate, no new
design questions), then Get Identity Details on its own (a GET, a
different enough shape), then Change Password on its own (needs its own
request schema and has the most exception cases of anything left).

Nothing new architecturally here — every decision (UUID-typed path
params, letting the app-wide handler cover domain exceptions, enums on
request schemas so Pydantic rejects bad values before the endpoint body
runs) was already established in Batch-19/20's earlier siblings. The one
new schema, `LockIdentityRequestSchema`, reuses the `LockReason` enum
directly as the field type — same trick as `actor_type` on registration
— so an invalid lock reason gets rejected as a 422 by Pydantic itself,
never reaching `LockIdentity.execute()` at all.

---

## Session 25 — 2026-08-07 — Batch-19: Activate endpoint, and a near-miss 500

Wired `POST /identities/{identity_id}/activate` — same thin shape as the
other two endpoints, no request body. Caught a real gap before it shipped:
the path param was first typed `str`, which meant a malformed id would
reach `IdentityId.from_string()` and raise `InvalidIdentityIdError`. That
exception is a plain `ValueError`, not an `IdentityDomainError` — so
`errors.py`'s app-wide handler, which only listens for the
`IdentityDomainError` hierarchy, would never have caught it, and the
request would have surfaced as an unhandled 500 instead of a sensible
4xx. Fixed by typing the parameter `UUID` instead of `str` — FastAPI/
Pydantic then rejects a malformed id automatically, with a 422, before
the use case (or any domain exception) is ever involved. No new
exception-handler mapping needed; the fix was choosing a more precise
type at the boundary, not adding another `except`.

Also made good on the note from Session 22: `test_authenticate_endpoint.py`'s
`_register_and_activate` helper used to activate a row by reaching
directly into `SqlAlchemyIdentityRepository`, because Activate had no
endpoint yet. Now that it does, the helper just calls the real endpoint —
one less place in the test suite that goes around the HTTP layer.

---

## Session 24 — 2026-08-07 — Alembic deep-dive: how it actually works

Before committing Batch-18, walked through Alembic's mechanics in detail
rather than just showing it working. Covered:

- **`alembic.ini`** — read first, before anything else. `script_location`
  points at `alembic/`; `prepend_sys_path = .` is the fix from the
  previous session's `ModuleNotFoundError` — Alembic's own loader doesn't
  add the working directory to `sys.path` the way `python -m` does.
- **`alembic/env.py` is executed, not imported** — it runs top to bottom
  on every single `alembic` command. It imports `get_settings()` and
  `Base` from this project's real `infrastructure/` package (importing
  `Base` transitively registers `IdentityModel` onto `Base.metadata`,
  which is how Alembic learns about the `identities` table at all — same
  metadata the app already builds against, not a separate description),
  injects the real database URL from `.env` into
  `config.set_main_option("sqlalchemy.url", ...)`, and sets
  `target_metadata = Base.metadata` — the single line that later drives
  `--autogenerate` diffing.
- **`stamp head` vs `upgrade head`** — `stamp` never runs a migration's
  `upgrade()` function at all; it only writes a row into Alembic's own
  `alembic_version` bookkeeping table, recording "trust me, the schema
  already matches this revision." `upgrade` actually executes the SQL.
  `stamp` was the right call for Prashant's dev DB specifically because
  the table already existed (from the pre-Alembic `create_all()` era)
  and already matched migration `0001` exactly — nothing needed to
  change, only to be recorded.
- **The revision chain** — ordering lives in the files themselves
  (`revision`/`down_revision`), not filenames or timestamps. `0001` has
  `down_revision = None`, making it the root; `head` means "the newest
  revision reachable by following that chain."
- **`script.py.mako`** — a Mako template (Jinja-like), used only at
  `alembic revision -m "..."` generation time to stamp out a new
  migration file's skeleton. Never executed as part of running
  migrations; `0001` was written by hand in the same shape this template
  would have produced, since autogenerate needs a live DB connection
  this session can't reach.
- **Who's responsible for `create_all()` now, since it was removed from
  `verify_identity_vertical.py`?** Nobody automatically — that's the
  point. `alembic upgrade head`, run manually once against a fresh
  database, is now the only thing that creates the schema.
  `verify_identity_vertical.py` and `alembic/env.py` were never actually
  wired together in code — they're siblings, not caller/callee. Their
  only relationship is indirect: both call the same `get_settings()`
  (same database) and both rely on the same `Base`/`IdentityModel`
  definitions (same schema description). Removing the script's own
  `create_all()` call didn't disconnect a wire; there never was one — it
  just stopped the script from quietly building its own private copy of
  the schema. On a database with no `identities` table yet, running the
  script (or the API) before `alembic upgrade head` now fails loudly with
  a Postgres "relation does not exist" error, which is the intended
  behavior: a missing migration should be visible, not silently patched
  over.

Diagram saved for reference:
`docs/development/diagrams/alembic-sqlalchemy-flow.svg` — two parallel
flows (application runtime vs. Alembic CLI) both starting from `.env`
and the ORM models, never calling each other, converging only on the
same Postgres database — one writing rows, the other writing schema.

![SQLAlchemy and Alembic flow](diagrams/alembic-sqlalchemy-flow.svg)

---

## Session 23 — 2026-08-07 — Batch-18: Alembic migrations replace ad hoc create_all

Chose this over wiring another endpoint because it's a real gap, not
speculative hardening: the schema so far only ever existed via
`Base.metadata.create_all()`, called ad hoc from `verify_identity_vertical.py`
and test fixtures. That has no history — there was no way to evolve an
existing database from one shape to another, only recreate it from
scratch. Alembic fixes that going forward.

`env.py` reads the real database URL from `infrastructure.config`, the
same settings object every other part of the app already uses, rather
than a value duplicated in `alembic.ini` — the two would drift eventually
if migrations connected to a different database than the app.

The initial migration (`0001_create_identities_table.py`) is hand-written
rather than autogenerated. Autogenerate needs a live connection to diff
the current database against the models; this session still can't reach
Prashant's real Postgres (the bash tool's UNC-path limitation, same one
noted every session so far), so I matched `IdentityModel` column-for-
column by hand instead of running the command myself.

Deliberately left both integration-test `engine` fixtures using
`Base.metadata.create_all()` rather than switching them to run real
migrations — documented explicitly in both files as intentional, not
overlooked: Alembic owns real schema evolution, tests build their own
disposable schema from current metadata for speed. Worth revisiting only
if the two ever actually describe different schemas.

One real wrinkle: Prashant's dev Postgres already has an `identities`
table from every prior batch's `create_all()` runs, so migration `0001`
can't just apply cleanly as a fresh `CREATE TABLE` — gave two options
(drop-and-recreate, or `alembic stamp head` to mark it as already-applied
without touching data) rather than picking one silently, since dropping
data is not always the right call even in a disposable local project.

Also hit a real bug on first run: `alembic stamp head` failed with
`ModuleNotFoundError: No module named 'infrastructure'`. Cause: Alembic's
env.py loader doesn't add the working directory to `sys.path` the way
`python -m` does, so `env.py`'s own imports of this project's packages
had nothing to resolve against. Fix was one line in `alembic.ini`:
`prepend_sys_path = .` — a setting `alembic init` normally generates by
default, which I'd omitted writing `alembic.ini` by hand instead of
running that command. After the fix, `alembic stamp head` then
`alembic current` both succeeded, confirming `0001 (head)`.

Prashant deliberately chose not to commit this batch yet — wants to
understand Alembic's mechanics (env.py's role, the revision chain,
stamp vs. upgrade, how `target_metadata` drives autogenerate) before
it goes in, not just see it work. That conversation is queued for next
session, before Batch-18 is considered actually done.

---

## Session 22 — 2026-08-07 — Batch-17: Authenticate endpoint, and testing around a gap

Wired `POST /identities/authenticate` — same thin-router shape as
Register. The interesting decision was on the request schema: unlike
`RegisterIdentityRequestSchema`, the login schema has no `min_length` on
password. Password *policy* (length, eventually complexity) is a rule
about setting a credential; presenting one at login is just "does it
match," and a too-short password there should read as wrong credentials
(401) like any other wrong password, not a malformed-request 422.

Testing this properly ran into a real gap: `AuthenticateIdentity` refuses
anything but an Active identity, but Activate Identity has no HTTP
endpoint yet — Batch-17 is the first HTTP endpoint whose success path
depends on state only reachable through a different, not-yet-built
endpoint. Rather than fake that path or skip the success case, tests
register through the real HTTP endpoint, then activate the resulting row
directly through `SqlAlchemyIdentityRepository`, using the same session
the test's `TestClient` is wired to. That's setup, not a shortcut around
what's being tested — the actual authenticate call still goes through
the real endpoint. This also surfaced the natural next endpoint to wire:
Activate, so this workaround becomes unnecessary for future tests too.

Extracted the `engine`/`session`/`client` fixtures that both endpoint
test modules now need into `apps/api/tests/conftest.py` rather than
copy-pasting them — the first real refactor inside `apps/api/`.

---

## Session 21 — 2026-08-07 — Batch-16: Story 04 kickoff, the first HTTP endpoint

Decided to pivot to Story 04 (API layer) rather than closing out Identity's
last four use cases first (UC-002/005 need a token capability, UC-006/007
need real Role management) — reasoning: seven use cases already cover the
full core flow, none of the four blockers block an API, and the API is
what makes Identity actually *usable* and is a prerequisite for the GUI
that's the project's own stated finish line. Marked all four pending use
cases explicitly in `USE_CASES.md`'s catalogue table and in
`MASTER_PROGRESS.md`, so "pending" doesn't quietly become "forgotten."

Built the FastAPI skeleton (`apps/api/`) and wired exactly one endpoint,
`POST /identities` (Register Identity), the same one-thing-at-a-time
discipline every other batch has followed. Notable design choices:
the app's `lifespan` calls the *same* `initialize_application()` every
verification script already uses — no separate init path just for HTTP;
the per-request `Session` dependency doesn't need a transaction wrapper,
because `SqlAlchemyIdentityRepository.save()` already commits internally
(discovered by rereading Batch-09's code rather than assuming); and one
exception handler is registered for the whole `IdentityDomainError`
hierarchy, mapping each concrete exception to an HTTP status with the
reasoning documented per-exception — the same "one seam, not scattered
try/excepts" idea `infrastructure/exceptions/translation.py` already
established for the persistence/security boundary, just one layer up at
the HTTP boundary.

The response schema is a deliberately thin projection (id, email,
actor_type, status, created_at) rather than the full aggregate — this is
the "Identity Summary" read-model that UC-011's docstring flagged as owed
back in Batch-14, finally built because this is the first place anything
outside a script or pytest actually serializes an Identity.

**Worth remembering:** the `bash` tool still can't reach the UNC-path
workspace folder (confirmed broken again this session), so `uv sync`,
`pytest`, and running the API all still have to happen on Prashant's side
— I can write and reason about the code but can't execute it directly in
this project.

---

## Session 20 — 2026-08-07 — Batch-15: Deactivate Identity, and the seventh use case lands

Built `DeactivateIdentity` (UC-010) — same minimal shape as
Activate/Lock/Unlock: no domain service, just find-by-id, delegate to the
aggregate, save, return. The one thing worth noticing: `Identity.deactivate()`
has no "must currently be X" precondition — it works from Pending, Active,
or Locked straight to Deactivated. That's different from `lock()`, which
only works from Active. Not an inconsistency — deactivation reads as a
terminal, administrative action that should always be possible, whereas
locking only makes sense against something currently live. Extended
`verify_identity_vertical.py` to 14 steps: deactivates the identity at the
end and confirms login is correctly rejected afterward.

With this, seven real use cases (plus the uncatalogued Unlock companion)
now share one composition root and run together against real Postgres and
bcrypt: Register, Authenticate, Activate, Change Password, Lock, Unlock,
Get Identity Details, Deactivate. What's left in the Identity catalogue —
Verify Identity (UC-002) and Reset Password (UC-005) — needs a
verification-token capability that doesn't exist yet, a meaningfully
bigger scope than any batch so far. Next decision to make together:
build that token capability, build out real Role management, or treat
Identity as reference-complete and move to Story 04 (the API layer) or a
second domain.

---

## Session 19 — 2026-08-07 — Get Identity Details, reverted once, rebuilt identically

Explained the actual rule behind when a domain service gets built versus
when a use case just calls the aggregate directly: a service exists only
when the aggregate genuinely can't enforce a rule alone — either because
the rule needs data from outside the aggregate (repository) or a
technical capability the aggregate is deliberately barred from touching
(`PasswordHasher`). Lock and Unlock need neither, which is exactly why
Batch-13 has no service. Built Batch-14 (`GetIdentityDetails`, UC-011) as
the next illustration of the same point — the first read-only use case,
no domain service, no `repository.save()`, no events on the result.

Immediately after, Prashant caught that Batch-13 (Lock Identity + Unlock)
had never actually been committed to git — the commit hint was given, but
the `git commit` itself didn't happen before Batch-14's work started on
top of it. Reverted every Batch-14 change (`get_identity_details.py` and
its test deleted, `use_cases/__init__.py`, `composition.py`, and
`verify_identity_vertical.py` rolled back to their Batch-13 state,
`MASTER_PROGRESS.md`/this file corrected) so Batch-13 could be committed
cleanly on its own. Once that commit landed, rebuilt Batch-14 exactly as
designed the first time — same use case, same tests, same reasoning, no
redesign needed.

**Worth remembering for next time:** the standing process rule
("provide a git commit hint whenever code changes and I ask you to try
it") only closes the loop if the commit actually happens before the next
batch starts. Nothing to fix in the process itself — this was a one-off
missed step, not a flawed rule — but it's a concrete example of why the
rule exists: skipping it, even once, mixes two batches' changes together
in a way that's genuinely annoying to untangle after the fact.

---

## Session 18 — 2026-08-07 — Batch-13: Lock Identity, and its uncatalogued companion

Picked Lock Identity (UC-008) next. Before writing it, checked what
`Identity.activate()` actually does with a Locked identity — it refuses
outright ("Locked identity must be unlocked before activation."). That
meant building `LockIdentity` alone would create a one-way door: nothing
in the application layer could ever reverse it. `USE_CASES.md`'s
catalogue has no "Unlock Identity" entry — UC-009 is titled "Activate
Identity" and is about the Pending/Deactivated → Active transition, a
different event (`IdentityActivated`, not `IdentityUnlocked`) and a
different aggregate method entirely. So `UnlockIdentity` got built as an
explicitly-uncatalogued companion, documented as such rather than quietly
assigning it a UC number that isn't in the docs.

**A second piece of scaffolding finally used.** `InvalidLockReasonError`
has existed in `identity_exceptions.py` since one of the very first
sessions, never once raised — `LockReason` had no validating entry point,
only direct enum construction (`LockReason(value)`, raising a plain
`ValueError`). Gave it a `from_string()` classmethod, the same shape every
other string-backed value object in this domain already has
(`Email.from_string`, `RoleName.from_string`, ...), and routed
`LockIdentity`'s request through it. Direct construction still works
exactly as before — this was purely additive, nothing existing broke.
Two batches running now where the actual work was "notice something
already built was incomplete and finish it" rather than adding something
new from scratch — `translate_sqlalchemy_exception` reusing Batch-08's
pattern, `PlainPassword` closing UC-001/UC-004's unenforced policy rule,
and now this. Good sign the domain's own conventions are consistent
enough to keep finding real, small gaps instead of needing new patterns
invented each time.

**One more error-message nuance worth keeping.** Authenticating into a
locked account with the *correct* password raises `InvalidIdentityStateError`,
not `InvalidCredentialsError` — different from a wrong password or unknown
email, which both collapse into the same generic message on purpose
(Session 14). The two situations are opposites: hiding whether an account
exists protects against enumeration; once someone has already proven they
know the password, telling them specifically "this account is locked"
isn't a leak, it's just useful. `verify_identity_vertical.py` now
demonstrates both distinctions in one run.

**Where this leaves Identity:** five real use cases (Register, Authenticate,
Activate, Change Password, Lock) plus the Unlock companion, all sharing one
composition root, all exercised against real Postgres and bcrypt in
`verify_identity_vertical.py`'s now eleven-step walkthrough. Remaining
catalogued candidates: Get Identity Details (UC-011, simple — no domain
service, just find and return), Deactivate Identity (UC-010, same shape as
Activate). UC-002 and UC-005 both need a verification-token capability
that doesn't exist yet, meaningfully bigger scope than anything built so
far — worth treating as its own decision when we get there, not folded
into a quick batch.

---

## Session 17 — 2026-08-07 — Batch-12: Change Password, and a real gap closed

Picked Change Password (UC-004) as planned. Following it through surfaced
something that had been silently true since Batch-01: both UC-001 and
UC-004 declare "password must satisfy security policy" as a business
rule, and neither the domain nor either use case had ever actually
enforced it — `RegisterIdentity` would happily hash and store an empty
string. Fixed for both use cases at once with one new value object,
`PlainPassword`, rather than bolting a length check onto each use case
separately.

**A bug that only shows up with real bcrypt, not fakes.** The instinct for
"new password must differ from the current one" is to compare the two
`PasswordHash` values for equality. That's wrong, and wouldn't have been
caught by `FakePasswordHasher` alone, since the fake's `hash()` is a
deterministic string transform — hashing the same plaintext twice there
*does* produce equal hashes. Real bcrypt salts every call, so two hashes
of the identical plaintext are essentially never equal. The only correct
check is re-verifying the new plaintext against the *old* stored hash
(`password_hasher.verify(new_plaintext, old_hash)`), which is what
`PasswordChangeService` does. Worth remembering: a test double that's
*too* well-behaved (deterministic where the real thing is random) can
hide a bug the real adapter would have had all along.

**Third domain service, and the smallest one yet.** `PasswordChangeService`
needs only `PasswordHasher`, not `IdentityRepository` — Change Password
already has the `Identity` in hand by the time the service runs. Good
contrast with `EmailUniquenessChecker` and `AuthenticationService`, both
of which need the repository because they're answering "does something
matching X exist" questions the caller doesn't yet have an answer to.

**Where this leaves Identity:** four real use cases now share one
composition root — Register, Authenticate, Activate, Change Password —
and `verify_identity_vertical.py` walks all four in sequence against real
Postgres and bcrypt, ending by proving the old password is rejected after
a change. Next candidates: Lock Identity (the aggregate already supports
it, same shape as Activate), Get Identity Details, Deactivate Identity.

---

## Session 16 — 2026-08-07 — Roadmap checkpoint

Ran `verify_identity_vertical.py` against real Postgres for the first
time — Register, Activate, Authenticate (success), Authenticate (wrong
password) all printed correctly end to end. Then Prashant asked a bigger
question than any single batch: are we actually moving in the right
direction for the whole project, and what's the plan to get to GUI +
backend + DB + Redis and the rest?

Rather than answer from scratch, read the project's own roadmap docs
(`docs/architecture/roadmap/`, `docs/architecture/domains/README.md`,
`docs/engineering/journey/Milestones.md`, `docs/architecture/reference/Technology
Stack.md`) — this project had already answered most of "what's the plan,"
it just hadn't been read back since Identity work started. Findings:
Engineering Story 05 (Domain Development) is "in progress," Story 04
(Application Foundation — FastAPI, real endpoints, Alembic) is still fully
"planned," meaning nothing built in any session so far is reachable
outside a script or pytest. Identity is 1 of 8 catalogued domains. The
Technology Stack doc commits to FastAPI, Alembic, Qdrant, Redis, MinIO,
Celery, Gemini — none touched yet. And a real gap: no GUI technology is
named anywhere in the docs, despite the project brief mentioning one.

**Two decisions, recorded so they don't need re-deciding next session:**
keep extending the Identity domain rather than jumping to the API layer
or a second domain yet — full text and reasoning now in
`MASTER_PROGRESS.md`'s "Roadmap Checkpoint" section rather than only here,
since that's the doc meant to answer "what's the plan" going forward. GUI
technology stays explicitly undecided — a REST API works under almost any
frontend choice, so there's nothing to lose by deferring it until Story 04
actually exists.

**Next use case picked with reasoning, not just next-in-list:** Change
Password (UC-004) over Lock Identity or Get Identity Details, because it
reuses `PasswordHasher` in a genuinely new shape — verifying the *current*
password before hashing a new one — rather than repeating what
`AuthenticationService` already demonstrated. Lock Identity and Get
Identity Details are recorded as the next candidates after this one.

---

## Session 15 — 2026-08-07 — Batch-11: Activate Identity, and an honest checkpoint

Prashant asked two things together: build the third use case, and actually
*run* the vertical end-to-end — not just trust that green pytest output
means it works, but see it happen. Worth doing in that order: writing the
runnable script first, before deciding what the third use case even was.

**The script itself picked the use case.** To authenticate, an identity has
to be Active; to get there from Register's Pending Verification, the only
option was calling `identity.activate()` directly and saving it by hand —
there was no real use case for it. That gap only became visible by trying
to actually run the thing start to finish, which is exactly the value of
building this kind of script: pytest with fakes had been green for two
batches without ever exposing it, because the apps/identity tests each
construct their own already-Active or already-Pending fixture directly
rather than walking the real lifecycle. `ActivateIdentity` (UC-009) filled
the gap; the manual workaround was deleted from the script afterward.

**Simplest use case so far, and that's the interesting part.** Unlike
Register (needs a domain service for the uniqueness rule) or Authenticate
(needs one for credential matching), Activate doesn't get a domain service
— "does this id exist" isn't cross-aggregate business logic, just a plain
precondition, so the use case checks it directly. Good concrete example of
*not* over-applying a pattern: a domain service exists to hold genuine
business rules that need repository access, not as a mandatory wrapper
around every repository call.

**`scripts/verify_identity_vertical.py`** is new and deliberately outside
`scripts/verify.py`'s automatic "all" suite — it's the first verification
step in the project that actually needs a live Postgres connection (even
`verify_persistence.py` never issues a query). Keeping the default
`scripts.verify` run infrastructure-independent seemed like the existing,
if implicit, design intent, so this stays a separate, on-demand command
rather than silently changing what a bare `scripts.verify` requires.

**Checkpoint, honestly:** three real use cases now run against real
infrastructure through one shared composition root. Still simplified,
tracked, not hidden: roles are a JSON snapshot with no `RoleRepository`;
`record_login()` doesn't emit an event yet; there's no HTTP/API layer
calling any of this from outside a Python script; no Alembic migrations,
schema is created ad hoc via `Base.metadata.create_all`. None of these are
surprises — they're the exact gaps already named in earlier sessions. The
part that's real is real: the domain boundary is mechanically enforced,
not just reviewed, and every use case built this way has actually been
exercised against a live database, not only against fakes.

---

## Session 14 — 2026-08-07 — Batch-10: Authenticate Identity, a second real use case

First question of the day was about why 7 of yesterday's new integration
tests showed as SKIPPED rather than PASSED — turned out to be exactly the
fixture working as designed: it probes the configured Postgres connection
before running anything, and nothing was listening at `localhost:5432`, so
the whole module skips instead of failing. Not a bug, just a reminder that
"skipped" and "passed" mean different things and it's worth checking which
one a green run actually reported. Also explained what an ORM is in plain
terms, grounded in `IdentityModel`: it's the pattern of mapping Python
objects to database rows/columns, SQLAlchemy is the specific library doing
it, and `identity_mapper.py` exists specifically so that mapping is
hand-written and explicit rather than automatic — the same reasoning as
keeping `Identity` and `IdentityModel` as two separate classes in the first
place.

**A second domain service, and a reused invariant.** `AuthenticationService`
follows the same shape as `EmailUniquenessChecker` — needs the
`IdentityRepository` port to do its job, injected through the constructor,
never a concrete adapter. The more interesting decision: UC-003 has three
business rules (identity exists, must be Active, credentials match), but
the middle one — "must be Active" — was already enforced by
`Identity.record_login()` from Batch-01/02, and had just never been called
by anything yet. Rather than checking `is_active` a second time inside
`AuthenticationService`, `AuthenticateIdentity` just calls
`record_login()` right after credentials are verified and lets it raise.
One invariant, enforced in exactly one place, even though two different
"callers" (a future direct call, and now this use case) need it true.

**A real security property, essentially free.** "Identity must exist" and
"credentials must match" both raise the exact same `InvalidCredentialsError`
with the exact same message. If those were distinguishable, a caller could
tell registered emails apart from unregistered ones by which error came
back — a real attack technique (user enumeration). Collapsing them costs
nothing extra to write and closes that off.

**Where this leaves the Identity vertical:** two real use cases now run
end-to-end against real infrastructure — Register (Batch-07/08/09) and
Authenticate (this session) — sharing the same repository and password
hasher adapters via `apps/identity/composition.py`, which now has two
`build_*` functions side by side. Next decision, open with Prashant: a
third Identity use case (Change Password, Lock, Activate are all
candidates — the aggregate already supports all three), or start a second
domain using Identity's now-proven two-folder pattern as the template.

---

## Session 13 — 2026-08-06 — Batch-09: real Postgres repository, Identity vertical closed out

Before touching code, Prashant asked a conceptual detour: can a hash be
reversed, and how does bcrypt actually differ from a general-purpose hash
like SHA-256? Worth logging because it explains a design choice that would
otherwise look arbitrary: hashing is a one-way trapdoor by construction
(there is no inverse function, unlike encryption), so `verify()` never
decrypts — it re-hashes the login attempt and compares. Bcrypt's two real
differences from SHA-256 are a tunable cost factor (deliberately slow,
adjustable as hardware improves) and automatic per-call salting, which is
exactly what `test_hashing_the_same_password_twice_produces_different_hashes`
demonstrated last session. Argon2 came up too, as the memory-hard successor
bcrypt doesn't try to be.

**The harder half of "real infrastructure adapters."** Unlike bcrypt,
mapping `Identity` to a database row means keeping two shapes in sync by
hand: `domains.identity.src.aggregates.Identity` (business behavior, no
SQLAlchemy allowed) and a brand-new `IdentityModel` ORM class
(`infrastructure/persistence/models/identity_model.py`) that only knows
column types. Split the translation into its own file,
`infrastructure/persistence/identity_mapper.py` (`to_model`, `apply_to_model`,
`to_domain`), so `SqlAlchemyIdentityRepository` itself only orchestrates —
query, translate exceptions, commit — never mapping. Three files, three
single reasons to change.

**Real design fork, decided rather than asked, with reasoning tracked:**
should Roles be a fully normalized `roles`/`permissions` schema with
foreign keys, or an embedded JSON snapshot on the `identities` row? Went
with JSON, on the same logic already on record for `RegisterIdentity`
(Batch-07): there's no `RoleRepository` yet, roles aren't looked up, they're
synthesized inline — building a relational Role schema now would be
modeling a capability (Role management) that doesn't exist as a real use
case yet. Building it "properly" today would be over-building relative to
what's actually upstream of it.

**`save()` had to decide something the domain doesn't express:** Identity
has no "is this new or existing" flag, so the repository looks the row up
by primary key first (`session.get`) to decide insert vs. update. That's a
persistence-only question, correctly living in the persistence layer, not
leaking into the aggregate.

**The composition root, deferred twice, finally has something to compose.**
`apps/identity/composition.py` now wires `SqlAlchemyIdentityRepository` +
`BcryptPasswordHasher` into `RegisterIdentity` — the first file in the
project allowed to import concrete infrastructure classes on Identity's
behalf. Everything else under `apps/identity/` still only depends on the
domain's ports.

**Testing a real database honestly.** These integration tests are the first
in the suite that aren't hermetic — they hit whatever Postgres `.env`
points at. Since availability wasn't confirmed, the fixture probes the
connection first and calls `pytest.skip()` (not a failure) if it can't
connect, so the rest of the suite stays green on a machine with no Postgres
running. `save()` commits internally, so per-test isolation is a delete-all
in fixture teardown rather than a rollback — noted as a simplification a
real Unit-of-Work pattern would remove later.

**Where this leaves the Identity vertical:** UC-001 (Register Identity) now
runs start to finish against *real* infrastructure — real bcrypt hashing,
a real Postgres-backed repository — which was the whole point of choosing
"real infrastructure adapters" as the direction two sessions ago. Next
decision, open with Prashant: extend Identity with a second real use case
(Login/Authenticate is the natural next one, since `PasswordHasher.verify()`
and the repository already exist for it), or start a second domain using
Identity as the template.

---

## Session 12 — 2026-08-06 — Batch-08: real bcrypt adapter

Prashant chose "build real infrastructure adapters" over wiring more use
cases or starting a second domain — the reasoning: having one domain that's
*actually* real is worth more right now than the pattern existing twice
while nothing can run against real infrastructure. Split the work in two:
PasswordHasher first (no external dependency beyond a pure library, no
database needed), IdentityRepository second (needs a live Postgres, not
confirmed available yet).

**Where BcryptPasswordHasher lives, and why:** `infrastructure/security/`,
not `domains/identity/` or `apps/identity/`. It's a security capability,
not identity-specific business logic — matches how persistence/logging/
config are organized generically. It satisfies the domain's `PasswordHasher`
Protocol purely structurally: the adapter file never imports or references
that Protocol at all. That's the concrete demonstration of dependency
inversion actually working in the direction it's supposed to — the
adapter conforms to a contract the domain defined, without the domain
knowing the adapter exists.

**First real exception translation in the project.**
`infrastructure/exceptions/translation.py` had been sitting empty since the
Infrastructure Foundation story, with a docstring promising this exact
thing. Added `translate_bcrypt_exception`, typed `-> NoReturn` so mypy
understands the function never returns normally — the call site doesn't
need an unreachable `raise` afterward. Small technique, but a clean pattern
for the SQLAlchemy translation Batch-09 will need next.

**Testing note:** `test_hashing_the_same_password_twice_produces_different_hashes`
is the one test here that couldn't exist for `FakePasswordHasher` — bcrypt
salts every hash, so hashing the same password twice produces two different
stored values that both still verify correctly. Worth remembering as a
real property of the technology the fake couldn't teach us anything about.

**Next:** Batch-09, the harder half — a real ORM model (necessarily a
separate class from the `Identity` aggregate, since the domain can never
import SQLAlchemy), a `SqlAlchemyIdentityRepository` mapping between the
two shapes in both directions, and finally the composition root that's
been deliberately deferred twice now.

---

## Session 11 — 2026-08-06 — Batch-07: UC-001 running end-to-end

Built `apps/identity/` for the first time. `PasswordHasher` joined
`IdentityRepository` as a second port in `domains/identity/src/repositories/`
— same reasoning as the repository: hashing algorithm choice is a tool the
domain shouldn't be coupled to, so it's a Protocol, satisfied for now by
`FakePasswordHasher` (a trivial reversible transform, tests-only).

`RegisterIdentity` (`apps/identity/use_cases/register_identity.py`) is the
first class in the project that actually sequences multiple domain pieces
into a complete business scenario: check uniqueness, hash the password,
create the aggregate, save it, drain its events. It deliberately contains
no business rules of its own — every real decision is delegated to the
domain; this class only sequences.

**Decision worth remembering:** did *not* build `apps/identity/composition.py`.
A composition root's job is wiring real adapters together, and there are no
real adapters yet — no SQLAlchemy repository, no bcrypt hasher. Building one
now would only be able to wire the same fakes the test already wires
directly, which would just be a second, redundant way of doing what the
end-to-end test does. Better to wait until real infrastructure adapters
exist and a composition root has something genuine to compose. Recorded as
deliberately deferred in `MASTER_PROGRESS.md`, not silently skipped.

**Known simplification, tracked openly:** the use case constructs a fresh
"Student" `Role` inline on every registration instead of looking one up,
since Role/Permission management isn't built as its own capability yet.
Correct enough to prove the vertical works; not correct enough to be final.

**Result:** `apps/identity/tests/test_register_identity.py` is the first
test in the project exercising the full stack together — use case, domain
service, aggregate, both ports — and it passes. UC-001 is a real, working
reference now, which was the actual goal of this session.

---

## Session 10 — 2026-08-06 — ADR-005 refinement, starting Batch-07

Prashant asked to complete the Identity vertical end-to-end as a working
reference before starting a second domain. Before building it, chased down
where the orchestration code should actually live, since it's a decision
that sets precedent for every future domain, not just Identity.

**Finding:** `ADR-005` (Vertical Slice Architecture, still "Accepted")
originally showed one `apps/<capability>/` folder per slice holding
*everything* — business rules, persistence, public interfaces, all
together. That's not what got built; `domains/identity/` holds the pure
business logic instead, and `apps/` is still empty. Cross-checked against
`docs/engineering/journey/04-Application Foundation.md` (a whole planned,
not-yet-built engineering story) which describes an Application layer that
"delegates work to business domains" — treating domains as a separate
thing the application layer calls into. That reading is consistent with
everything already built for Identity (zero infrastructure imports, now
boundary-tested) and gives a coherent two-folder pattern: `domains/` for
business logic, `apps/` for orchestration and composition, with a one-way
dependency from `apps/` to `domains/`.

**Decision:** treated this the same way as the earlier `IdentityStatus`
drift — the code had already found a workable, arguably better shape than
the original doc; updated `ADR-005` to document the two-folder split as
the refined, accepted architecture, with the original single-folder
version preserved verbatim underneath for history rather than deleted.
The refinement doesn't reverse the vertical-slice principle itself (still
one cohesive unit per business capability) — it just says that unit is
expressed as two cooperating folders, not one, so the dependency-inversion
rule is visible in the file tree, not only in a document.

**Next:** Batch-07 builds `apps/identity/` for real — a `PasswordHasher`
port (needed because hashing plaintext passwords is a domain-adjacent
concern the aggregate itself shouldn't perform, same category of decision
as `IdentityRepository`), a `RegisterIdentity` use case orchestrating
`EmailUniquenessChecker` → `PasswordHasher` → `Identity.create()` →
`IdentityRepository.save()` → `pull_domain_events()`, and a composition
root wiring it together — the first code in this project that actually
runs UC-001 start to finish.

---

## Session 9 — 2026-08-06 — Batch-06 Domain Service

First class in the domain with an injected dependency. `EmailUniquenessChecker`
enforces UC-001's "email must be unique" rule by querying `IdentityRepository`
(the port, constructor-injected) — this couldn't live on the `Identity`
aggregate itself, since an aggregate only has visibility into its own state,
and "is this email already taken" is inherently a question about every
Identity that exists. That's the textbook definition of a Domain Service per
`ARCHITECTURE.md`'s layer table: cross-aggregate business logic.

The architecturally interesting bit: this class depends on something (data
access) for the first time, and it's still fine — it depends on the port,
never a concrete adapter, so ADR-001 holds. The boundary test added last
session would catch it immediately if this file ever imported SQLAlchemy
instead. Tested against the `InMemoryIdentityRepository` fake from Batch-05,
reusing it rather than building a second fake — the whole point of writing
that fake against the port's contract, not its own internals, is that it's
reusable by anything else that needs an `IdentityRepository`.

**Where things stand:** the Identity domain now has a complete vertical
slice — aggregate, entities, value objects, domain events, a repository
port, and a first domain service. No Application layer exists yet to wire
these together into an actual runnable use case (nothing calls
`EmailUniquenessChecker` → `Identity.create()` → `repository.save()` →
`pull_domain_events()` in sequence — that orchestration is the Application
layer's job, and `services/` here is a *domain* services folder, not that).
Left as an open decision for next session: build that orchestration next,
or move on to a second domain. Not assumed either way.

---

## Session 8 — 2026-08-06 — Architecture boundary test

Prashant asked for confirmation that everything built so far actually
follows the ports-and-adapters principle (loose coupling so infrastructure
can be swapped without touching the domain), not just claims to. Audit
result: no deviation found — value objects, entities, the aggregate,
domain events, and the repository port all import only the standard
library and each other; `IdentityRepository` returns the domain aggregate
itself, never a raw DB row, which is the detail that actually prevents
infrastructure types from leaking upward.

One honest gap, though: that guarantee rested entirely on manual review.
Nothing in `scripts.verify` would have caught it if a future change
accidentally imported SQLAlchemy inside `domains/*/src/`. Added
`tests/architecture/test_domain_boundaries.py` to close that gap — it
AST-parses every file under `domains/*/src/` and fails if any forbidden
top-level import (SQLAlchemy, FastAPI, Redis, Celery, AI provider SDKs,
generic HTTP clients) shows up. Runs automatically as part of the existing
`pytest` step in `scripts.verify` — confirmed via `scripts/constants.py`
that both `mypy` and `pytest` already scan the whole repo (`.`), so no
changes to the verify script itself were needed, just adding the test file.

Chose AST parsing over a text/regex search specifically to avoid false
positives from a forbidden name appearing in a comment or docstring, and
scoped the check to `domains/*/src/` only — `domains/*/tests/` stays
exempt, since integration tests will legitimately need real infrastructure
later.

This is a good general pattern worth remembering: a documented
architectural rule and an *enforced* one are different levels of
guarantee. Converting "the docs say X" into "the build fails if not X" is
usually cheap relative to the confidence it buys, and is worth doing for
any rule that matters enough to write down in the first place.

---

## Session 7 — 2026-08-06 — Batch-05 Repository Port

**The core idea:** a Repository gives the rest of the system the illusion
of an in-memory collection of aggregates — "find the Identity with this
email," "save this Identity" — without the caller knowing whether that's a
SQL query or a dictionary lookup. This is ADR-001's dependency inversion
made concrete: the *domain* defines the interface it needs (the **port**,
in domain language — `find_by_email`, not SQL), and infrastructure code
will later depend on and implement that interface (the **adapter**), not
the other way around. That's why `IdentityRepository` lives inside
`domains/identity/src/repositories/`, per `ARCHITECTURE.md`'s package
diagram, rather than under a generic `infrastructure/` folder.

**Decision: Protocol, not ABC.** Chose structural typing again, consistent
with `DomainEvent` from Batch-04 — any class with the right method shapes
satisfies the port automatically, no inheritance required, checked by
mypy. The alternative (ABC + `@abstractmethod`) would enforce completeness
at instantiation time rather than just at type-check time, which is a real
trade-off, but consistency with the established pattern won out.

**Scope: three methods only** — `save`, `find_by_id`, `find_by_email` —
derived from what's actually needed today (UC-001's email-uniqueness rule,
UC-003's authentication lookup, basic persistence), not from a generic
"what might a repository ever need" brainstorm. Same YAGNI discipline as
the domain events batch: no `list()`/`delete()`/search methods until a
real use case demands them.

**Built an in-memory fake, not a real adapter.** `InMemoryIdentityRepository`
lives under `tests/`, not `src/` — it's explicitly a test double, not
production code, since a real SQLAlchemy-backed adapter needs ORM models
and migrations that don't exist yet and are out of scope for this batch.
The contract tests are written to describe what *any* conforming adapter
must do, not what the fake happens to do — so when a real adapter shows up
later, the same test assertions are the bar it needs to clear.

**Next task (proposed, not confirmed):** a Domain Service for the
email-uniqueness check. This is a good first example of *why* Domain
Services exist as a distinct layer — "is this email already taken"
requires querying across all identities via the repository, which is a
cross-aggregate concern that the `Identity` aggregate itself has no way to
perform (an aggregate only knows about itself).

---

## Session 6 — 2026-08-06 — Batch-03 complete, Batch-04 Domain Events

**Batch-03 wrap-up:** finished Aggregate Hardening — added `ActorType` to the
`Identity` aggregate (Invariant 4), swapped bare `ValueError` for domain
exceptions, and resolved the `IdentityStatus` naming drift. Decision: the
code's `LOCKED` status (paired with `LockReason` for system-vs-admin detail)
was judged richer than the original doc's flat `Suspended`, so the docs were
updated to match the code rather than the reverse — a concrete example of
implementation discovering a better model than the initial design doc
assumed. `PENDING`→`PENDING_VERIFICATION` and `DISABLED`→`DEACTIVATED` went
the other way (code renamed to match docs), since those were pure synonyms
with no modeling difference. Also renamed `disable()`→`deactivate()` on the
aggregate for the same ubiquitous-language reason. Removed the dead
`shared/` and `constants/` scaffolding (never wired in, not even in
`ARCHITECTURE.md`'s package diagram).

**Batch-04: Domain Events.** The core architecture idea this session:
`ARCHITECTURE.md` says "Aggregates create events. Application Services
publish them." Aggregates can't publish (ADR-001 forbids the domain layer
from depending on any messaging infrastructure), so instead the aggregate
*records* events to a private in-memory list, and exposes one drain method,
`pull_domain_events()`, for the (still-nonexistent) application layer to
call once it exists. Built a `DomainEvent` Protocol plus 9 concrete event
dataclasses — one per real state-changing method the aggregate already has
(`create`, `activate`, `deactivate`, `lock`, `unlock`, `change_email`,
`change_password`, `assign_role`, `revoke_role`). Deliberately did *not* add
events for `verify()`/delete-style operations that don't exist in the
aggregate yet, or for `record_login()`, which `USE_CASES.md` itself marks
optional/future — events should describe real behavior, not aspirational
use cases.

Two design details worth remembering:
- **Construction vs. reconstruction.** `__init__` runs both when building a
  brand-new `Identity` via `create()` and when reconstructing one from
  storage later. Only `create()` should emit `IdentityRegistered` — loading
  an existing identity must never re-announce "this was just registered."
  So the event is recorded inside `create()`, after calling `cls(...)`, not
  inside `__init__` itself.
- **PasswordChanged carries no credential material.** Directly enforces
  Invariant 6 ("credentials must never leave the Identity aggregate") at
  the event level, not just via the aggregate's own encapsulation — tested
  explicitly by asserting the event's dataclass fields are exactly
  `{identity_id, occurred_at}`.

**Next task:** proposed Batch-05 — define an `IdentityRepository` port
(protocol) so the aggregate can eventually be persisted and reconstructed,
plus contract tests against an in-memory fake (no real database yet). Not
yet confirmed with Prashant — flagged as a suggestion in `MASTER_PROGRESS.md`.

---

## Session 5 — 2026-08-06 — Documentation audit & Identity aggregate production review

**Context:** Resumed work on the project after a gap. First pass at
understanding the codebase (via Cowork) missed the top-level `domains/`
folder entirely and reported the project as having zero implementation —
wrong. Correcting that mistake surfaced a real, tested Identity domain
slice, but also two progress trackers (`MASTER_PROGRESS.md` and
`IMPLEMENTATION_ROADMAP.md`) that disagreed with each other and with the
code.

**What we found on disk (`domains/identity/`):**
- Batch-01 complete: 12 value objects + tests (IdentityId, Email,
  PasswordHash, IdentityStatus, ActorType, RoleId, RoleName, PermissionId,
  PermissionName, Description, LockMetadata, LockReason), 2 entities +
  tests (Role, Permission).
- Batch-02 complete: the `Identity` aggregate root (create, activate,
  disable, lock/unlock, role assignment, credential change, login
  recording) + 4 test files + conftest.
- `services/`, `repositories/`, `events/`, `constants/`, and
  `shared/{enums,protocols,utils,validators}.py` all exist as empty
  stubs — expected for `repositories`/`services`/`events` (later batches),
  but `shared/` and `constants/` turned out to be dead scaffolding not even
  present in `ARCHITECTURE.md`'s package diagram.

**Production review of the Identity aggregate**, checked against
`DOMAIN_MODEL.md`'s 7 invariants and `ARCHITECTURE.md`'s coding
guidelines. Findings:

1. **Invariant 4 not enforced.** "Every Identity must have exactly one
   ActorType" — the `ActorType` value object is fully built and tested,
   but the `Identity` aggregate has no field for it at all.
2. **Exceptions guideline violated.** `ARCHITECTURE.md` says "raise
   domain-specific exceptions," but the aggregate and `LockMetadata` raise
   bare `ValueError` throughout — and the tests assert on `ValueError`
   too, so it's a consistent pattern, not a slip. The irony:
   `InvalidIdentityStateError` and `InvalidLockMetadataError` already
   exist in `identity_exceptions.py` for exactly this purpose and are
   never used.
3. **Naming drift.** Code uses `IdentityStatus.PENDING/ACTIVE/LOCKED/
   DISABLED`; `DOMAIN_MODEL.md`'s ubiquitous-language table says "Pending
   Verification / Active / Suspended / Deactivated." Not a functional bug,
   but the docs treat ubiquitous language as a first-class goal, so worth
   resolving rather than leaving to drift further.
4. Invariants 1, 2, 5, 7 hold up fine. Invariant 3 (only Active identities
   authenticate) is partially covered — `record_login()` checks it, but
   there's no `authenticate()` use case yet, which is correctly out of
   scope until repositories/services exist. Invariant 6 (credentials never
   leave the aggregate) can't really be enforced at the aggregate level
   alone — it's a service/repository-layer concern for a later batch.

**Decision:** these three fixes aren't a detour — they map directly onto
`MASTER_PROGRESS.md`'s already-planned **Batch-03 "Aggregate Hardening"**.
So we're proceeding in the existing planned order, just with concrete
content now attached to it.

**Documentation decisions made this session:**
- `MASTER_PROGRESS.md` is the single source of truth for status.
  `IMPLEMENTATION_ROADMAP.md` is deprecated as a live tracker (it had
  drifted to showing only `IdentityId` done) but kept for its milestone
  numbering and ADR table as historical reference, with a banner pointing
  here and to `MASTER_PROGRESS.md`.
- Fixed `docs/engineering/journey/Milestones.md`: story 05 "Domain
  Development" was marked Planned while Identity domain work was
  demonstrably in progress — updated to In Progress.
- Created this file to carry the session-by-session narrative that
  neither of the status trackers is designed to hold.

**Next task:** Batch-03, item 1 — replace bare `ValueError` with domain
exceptions across the `Identity` aggregate and `LockMetadata`, updating
the tests that currently assert on `ValueError`. Then item 2 — add
`ActorType` to the aggregate and enforce Invariant 4.

**Open item:** the sandbox shell couldn't run `pytest`/`mypy`/`ruff` this
session (UNC path error on every command). Reasoning through correctness
carefully in the meantime; full verification (`scripts.verify all`) should
be run locally once each Batch-03 change lands.

---

## Sessions 1–4 — prior to 2026-08-06 (backfilled from `IMPLEMENTATION_ROADMAP.md`'s session history)

> These predate this log's creation. Summarized from the original
> "Session History" table for continuity — see `docs/architecture/adr/`
> and `docs/engineering/journey/` for the fuller record of what was
> decided in this period.

- **Session 4 — Identity Domain & Developer Tooling.** Built out the
  Identity domain's Batch-01/02 (value objects, entities, aggregate,
  tests) and started the developer tooling scripts (`scripts.format`,
  `scripts.verify`, `scripts.clean`).
- **Session 3 — Logging & Configuration.** Established the Infrastructure
  Foundation capabilities: Configuration, Logging, Persistence,
  Exceptions, Bootstrap (per `docs/architecture/infrastructure/`).
- **Session 2 — Development Environment.** Set up `uv`, `pyproject.toml`,
  MyPy/Ruff/Pytest configuration, repository structure.
- **Session 1 — Architecture & Project Vision.** Wrote the full
  architecture corpus: vision/goals, domain model, ADR-001 through
  ADR-008, infrastructure design, roadmap. This is the ~60-file `docs/`
  tree that predates any code.
