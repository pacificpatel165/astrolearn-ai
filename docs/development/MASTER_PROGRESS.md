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
- [ ] Final Cleanup

### Production Review Findings (2026-08-06)

- [ ] Invariant 4 (exactly one ActorType) not enforced — `ActorType` value
      object exists and is tested, but `Identity` aggregate has no field
      for it
- [ ] Aggregate and `LockMetadata` raise bare `ValueError` instead of the
      domain exceptions `ARCHITECTURE.md` requires (`InvalidIdentityStateError`,
      `InvalidLockMetadataError` already exist and are unused)
- [ ] `IdentityStatus` values (`PENDING/ACTIVE/LOCKED/DISABLED`) drift from
      `DOMAIN_MODEL.md`'s ubiquitous language (`Pending Verification/Active/
      Suspended/Deactivated`) — decide and align one direction
- [ ] `domains/identity/src/shared/` (enums.py, protocols.py, utils.py,
      validators.py) is empty and undocumented in `ARCHITECTURE.md` — remove
      or document
- [ ] `domains/identity/src/constants/` is empty and not in `ARCHITECTURE.md`'s
      package diagram — remove or document

## Batch-03 — Aggregate Hardening

- [x] Replace bare `ValueError` with domain exceptions across aggregate + `LockMetadata`, update tests
- [ ] Add `ActorType` to `Identity` aggregate, enforce Invariant 4
- [ ] Resolve `IdentityStatus` naming drift; remove dead `shared/`/`constants/` scaffolding
- [ ] Test Improvements

## Batch-04

- [ ] Domain Events
- [ ] Event Tests

---

## Current Task

➡ Batch-03: add `ActorType` to the Identity aggregate, enforce Invariant 4

---

## Next Task

➡ Batch-03: resolve `IdentityStatus` naming drift; remove dead `shared/`/`constants/` scaffolding