# AstroLearn AI - Master Progress

> **This is the single source of truth for implementation status.**
> `IMPLEMENTATION_ROADMAP.md` is kept for historical milestone numbering
> and ADR reference only — its live status fields are deprecated in favor
> of this file. For the narrative behind each change (what we learned,
> why we made a decision), see `LEARNING_LOG.md`.

## Overall Progress

| Milestone | Status |
|-----------|--------|
| 1. Project Foundation | ✅ |
| 2. Developer Tooling | 🚧 |
| 3. Identity Domain | 🟡 |
| 4. Infrastructure | ⬜ |
| 5. Knowledge Domain | ⬜ |
| 6. Learning Domain | ⬜ |
| 7. Assessment Domain | ⬜ |
| 8. AI Intelligence | ⬜ |
| 9. Integration Domain | ⬜ |
| 10. Deployment | ⬜ |

## Architecture Decision Records

| ADR | Decision | Status |
|-----|----------|--------|
| ADR-001 | Business domains independent of infrastructure | ✅ Accepted |
| ADR-002 | Long-running processes are event-driven | ✅ Accepted |
| ADR-003 | Workers execute jobs, not business logic | ✅ Accepted |
| ADR-004 | Modular monolith first | ✅ Accepted |
| ADR-005 | Vertical slice architecture | ✅ Accepted |
| ADR-006 | Shared kernel only once ≥3 domains need it | ✅ Accepted |
| ADR-007 | Infra capabilities expose one public API | ✅ Accepted |
| ADR-008 | Infra exceptions translated at the boundary | ✅ Accepted |

---

# Milestone 2 - Identity Domain

## Batch-01

- [✅] Package Structure
- [✅] Value Objects
- [✅] Entities
- [✅] Unit Tests

## Batch-02

- [✅] Identity Aggregate
- [✅] Aggregate Tests
- [✅] Production Review — completed 2026-08-06, see `LEARNING_LOG.md`
- [✅] Final Cleanup

### Production Review Findings (2026-08-06) — all resolved in Batch-03

- [✅] Invariant 4 (exactly one ActorType) not enforced — `ActorType` value
      object exists and is tested, but `Identity` aggregate has no field
      for it
- [✅] Aggregate and `LockMetadata` raise bare `ValueError` instead of the
      domain exceptions `ARCHITECTURE.md` requires (`InvalidIdentityStateError`,
      `InvalidLockMetadataError` already exist and are unused)
- [✅] `IdentityStatus` values (`PENDING/ACTIVE/LOCKED/DISABLED`) drift from
      `DOMAIN_MODEL.md`'s ubiquitous language (`Pending Verification/Active/
      Suspended/Deactivated`) — decide and align one direction
- [✅] `domains/identity/src/shared/` (enums.py, protocols.py, utils.py,
      validators.py) is empty and undocumented in `ARCHITECTURE.md` — remove
      or document
- [✅] `domains/identity/src/constants/` is empty and not in `ARCHITECTURE.md`'s
      package diagram — remove or document

## Batch-03 — Aggregate Hardening ✅ Complete (2026-08-06)

- [✅] Replace bare `ValueError` with domain exceptions across aggregate + `LockMetadata`, update tests
- [✅] Add `ActorType` to `Identity` aggregate, enforce Invariant 4
- [✅] Resolve `IdentityStatus` naming drift (`PENDING_VERIFICATION`/`DEACTIVATED`
      in code; docs updated to `Locked`/`IdentityLocked` to match the richer
      code model); remove dead `shared/`/`constants/` scaffolding
- [✅] Test Improvements — renamed tests to match, added `test_actor_type_is_set`

## Batch-04 — Domain Events ✅ Complete (2026-08-06)

- [✅] Domain Events — `DomainEvent` protocol + 9 events (IdentityRegistered,
      IdentityActivated, IdentityDeactivated, IdentityLocked, IdentityUnlocked,
      EmailChanged, PasswordChanged, RoleAssigned, RoleRevoked), one per real
      aggregate mutator; `pull_domain_events()` drain method added
- [✅] Event Tests — `tests/events/test_identity_events.py`, covering event
      content, no-op methods recording nothing, reconstruction vs. creation,
      and PasswordChanged carrying no credential material (Invariant 6)

## Batch-05 — Repository Port ✅ Complete (2026-08-06)

- [✅] Define `IdentityRepository` protocol — `save`, `find_by_id`, `find_by_email`
      only (matches today's real use cases; no speculative `list`/`delete`)
- [✅] Repository contract tests — `InMemoryIdentityRepository` fake +
      `tests/repositories/test_identity_repository_contract.py`, including an
      explicit `isinstance` check proving structural (not inheritance-based)
      Protocol conformance

## Architecture Boundary Enforcement ✅ Complete (2026-08-06)

- [✅] `tests/architecture/test_domain_boundaries.py` — AST-scans every file
      under `domains/*/src/` for forbidden infrastructure imports
      (SQLAlchemy, FastAPI, Redis, Celery, AI provider SDKs, etc.),
      mechanically enforcing ADR-001 instead of relying on review alone

## Batch-06 — Domain Services ✅ Complete (2026-08-06)

- [✅] `EmailUniquenessChecker` — enforces UC-001's "email must be unique"
      rule; constructor-injected with the `IdentityRepository` port (never a
      concrete adapter); raises `EmailAlreadyRegisteredError` (new exception)
      when violated
- [✅] Tests — `tests/services/test_email_uniqueness_checker.py`, using the
      `InMemoryIdentityRepository` fake from Batch-05

## ADR-005 Refinement ✅ Complete (2026-08-06)

- [✅] Decided: complete the Identity vertical end-to-end (one full working
      use case) as a reference before starting a second domain
- [✅] Found and resolved a real drift: ADR-005 originally showed one
      `apps/<capability>/` folder holding everything; actual code put pure
      business logic under `domains/identity/`. Updated ADR-005 to document
      the refined two-folder pattern (`domains/` = business logic,
      `apps/` = orchestration/composition, one-way dependency) as the
      accepted architecture going forward, not just for Identity

## Batch-07 — Application Layer: Register Identity end-to-end ✅ Complete (2026-08-06)

- [✅] `PasswordHasher` port — `domains/identity/src/repositories/`, next to
      `IdentityRepository`; that folder is now documented as this domain's
      outbound-ports home generally, not strictly persistence-only
- [✅] `FakePasswordHasher` + contract tests — `domains/identity/tests/repositories/`
- [✅] `apps/identity/use_cases/register_identity.py` — `RegisterIdentity`
      orchestrates `EmailUniquenessChecker` → `PasswordHasher` →
      `Identity.create()` → `IdentityRepository.save()` →
      `pull_domain_events()` for UC-001
- [✅] End-to-end test — `apps/identity/tests/test_register_identity.py`,
      exercising every layer of the Identity vertical together for the
      first time (7 tests: creation, persistence, password hashing, default
      role, event production, and email-uniqueness enforcement)
- [⏸] `composition.py` — deliberately **not built**. A composition root
      wires *real* adapters together; there are no real adapters yet (no
      SQLAlchemy-backed repository, no bcrypt-backed hasher — that's a
      future Infrastructure Adapters batch). Writing one now would only be
      able to wire fakes, which is just what the end-to-end test already
      does. Revisit once real adapters exist.

**Known simplification, tracked not hidden:** `RegisterIdentity` builds a
fresh "Student" `Role` inline on every registration rather than looking one
up, because Role/Permission management doesn't exist as its own capability
yet (no `RoleRepository`). Fine for proving the vertical works end-to-end;
needs revisiting once Role management is built.

---

## Current Task

➡ Not yet decided — the Identity vertical slice is now complete end-to-end
for UC-001 (the working reference asked for). Candidates: wire more Identity
use cases (Authenticate, Verify) the same way, build real infrastructure
adapters to replace the fakes, or start a second domain using this same
domains/ + apps/ pattern. Needs a decision.

---

## Next Task

➡ TBD