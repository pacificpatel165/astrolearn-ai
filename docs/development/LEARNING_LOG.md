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
