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

- [x] Package Structure
- [x] Value Objects
- [x] Entities
- [x] Unit Tests

## Batch-02

- [x] Identity Aggregate
- [x] Aggregate Tests
- [x] Production Review — completed 2026-08-06, see `LEARNING_LOG.md`
- [x] Final Cleanup

### Production Review Findings (2026-08-06) — all resolved in Batch-03

- [x] Invariant 4 (exactly one ActorType) not enforced — `ActorType` value
      object exists and is tested, but `Identity` aggregate has no field
      for it
- [x] Aggregate and `LockMetadata` raise bare `ValueError` instead of the
      domain exceptions `ARCHITECTURE.md` requires (`InvalidIdentityStateError`,
      `InvalidLockMetadataError` already exist and are unused)
- [x] `IdentityStatus` values (`PENDING/ACTIVE/LOCKED/DISABLED`) drift from
      `DOMAIN_MODEL.md`'s ubiquitous language (`Pending Verification/Active/
      Suspended/Deactivated`) — decide and align one direction
- [x] `domains/identity/src/shared/` (enums.py, protocols.py, utils.py,
      validators.py) is empty and undocumented in `ARCHITECTURE.md` — remove
      or document
- [x] `domains/identity/src/constants/` is empty and not in `ARCHITECTURE.md`'s
      package diagram — remove or document

## Batch-03 — Aggregate Hardening ✅ Complete (2026-08-06)

- [x] Replace bare `ValueError` with domain exceptions across aggregate + `LockMetadata`, update tests
- [x] Add `ActorType` to `Identity` aggregate, enforce Invariant 4
- [x] Resolve `IdentityStatus` naming drift (`PENDING_VERIFICATION`/`DEACTIVATED`
      in code; docs updated to `Locked`/`IdentityLocked` to match the richer
      code model); remove dead `shared/`/`constants/` scaffolding
- [x] Test Improvements — renamed tests to match, added `test_actor_type_is_set`

## Batch-04 — Domain Events ✅ Complete (2026-08-06)

- [x] Domain Events — `DomainEvent` protocol + 9 events (IdentityRegistered,
      IdentityActivated, IdentityDeactivated, IdentityLocked, IdentityUnlocked,
      EmailChanged, PasswordChanged, RoleAssigned, RoleRevoked), one per real
      aggregate mutator; `pull_domain_events()` drain method added
- [x] Event Tests — `tests/events/test_identity_events.py`, covering event
      content, no-op methods recording nothing, reconstruction vs. creation,
      and PasswordChanged carrying no credential material (Invariant 6)

## Batch-05 — Repository Port ✅ Complete (2026-08-06)

- [x] Define `IdentityRepository` protocol — `save`, `find_by_id`, `find_by_email`
      only (matches today's real use cases; no speculative `list`/`delete`)
- [x] Repository contract tests — `InMemoryIdentityRepository` fake +
      `tests/repositories/test_identity_repository_contract.py`, including an
      explicit `isinstance` check proving structural (not inheritance-based)
      Protocol conformance

## Architecture Boundary Enforcement ✅ Complete (2026-08-06)

- [x] `tests/architecture/test_domain_boundaries.py` — AST-scans every file
      under `domains/*/src/` for forbidden infrastructure imports
      (SQLAlchemy, FastAPI, Redis, Celery, AI provider SDKs, etc.),
      mechanically enforcing ADR-001 instead of relying on review alone

## Batch-06 — Domain Services (proposed, not yet confirmed)

- [ ] Email-uniqueness check as a Domain Service — "email must be unique"
      (UC-001) needs to query across all identities via `IdentityRepository`,
      which is a cross-aggregate concern the `Identity` aggregate itself
      cannot and should not perform

---

## Current Task

➡ Batch-06: confirm scope, then implement the email-uniqueness Domain Service

---

## Next Task

➡ TBD — depends on Batch-06 outcome