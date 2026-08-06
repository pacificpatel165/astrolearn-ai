# AstroLearn AI
## Implementation Roadmap

> [!WARNING]
> **Deprecated as the progress tracker.** This file drifted out of sync with
> actual implementation (it once showed only `IdentityId` complete while the
> full Identity aggregate already existed in code). As of 2026-08-06,
> **[`MASTER_PROGRESS.md`](MASTER_PROGRESS.md) is the single source of truth**
> for what's done, in progress, and next.
>
> This document is kept for its historical milestone numbering, ADR
> reference table, and Definition of Done — useful background, not a status
> feed. For the session-by-session narrative (what we learned, decisions
> made, why), see [`LEARNING_LOG.md`](LEARNING_LOG.md).

> **Purpose**
>
> This document is the master implementation roadmap for AstroLearn AI.
> It tracks completed work, current progress, upcoming milestones, and
> architectural decisions to ensure implementation stays aligned with the
> overall system design.

---

# Project Information

| Property | Value |
|----------|-------|
| Project | AstroLearn AI |
| Architecture | Domain-Driven Design + Clean Architecture |
| Current Version | v0.1.0 |
| Current Milestone | Milestone 2 – Developer Tooling |
| Status | 🚧 In Progress |

---

# Progress Legend

| Symbol | Meaning |
|--------|---------|
| ⬜ | Not Started |
| 🚧 | In Progress |
| ✅ | Completed |
| ⏸ | Deferred |
| ❌ | Cancelled |

---

# Overall Progress

| Milestone | Status |
|------------|--------|
| 1. Project Foundation | ✅ |
| 2. Developer Tooling | 🚧 |
| 3. Identity Domain | 🚧 |
| 4. Infrastructure | ⬜ |
| 5. Knowledge Domain | ⬜ |
| 6. Learning Domain | ⬜ |
| 7. Assessment Domain | ⬜ |
| 8. AI Intelligence | ⬜ |
| 9. Integration Domain | ⬜ |
| 10. Deployment | ⬜ |

---

# Milestone 1 – Project Foundation

## Status

✅ Completed

### Tasks

- [x] Repository initialization
- [x] Python project setup
- [x] UV package manager
- [x] Project structure
- [x] Logging configuration
- [x] Configuration management
- [x] MyPy configuration
- [x] Ruff configuration
- [x] Pytest configuration

---

# Milestone 2 – Developer Tooling

## Status

🚧 In Progress

### 4.7.2A Engineering Tooling

| Task | Status |
|------|--------|
| 4.7.2A.1 Refactor verify.py | ✅ |
| 4.7.2A.2 Create common.py | ✅ |
| 4.7.2A.2 Create constants.py | ✅ |
| 4.7.2A.3 Implement format.py | ✅ |
| 4.7.2A.4 Implement clean.py | ✅ |
| 4.7.2A.5 Verify subcommands | ⬜ |
| 4.7.2A.6 Developer Workflow | ⬜ |
| 4.7.2A.7 Final Review | ⬜ |

---

# Milestone 3 – Identity Domain

> [!NOTE]
> Detailed sub-task status (4.7.1–4.7.9) below is superseded — it lagged
> actual implementation. See `MASTER_PROGRESS.md` for current Batch status.
> Kept here only as the original planned breakdown for reference.

## Status

🚧 In Progress — see `MASTER_PROGRESS.md`

---

## Original Planned Breakdown (reference only)

| Step | Item |
|------|------|
| 4.7.1 | Package Structure |
| 4.7.2 | Value Objects |
| 4.7.3 | Entities |
| 4.7.4 | Aggregate Root |
| 4.7.5 | Domain Events |
| 4.7.6 | Repository Ports |
| 4.7.7 | Domain Services |
| 4.7.8 | Domain Tests |
| 4.7.9 | Architecture Review |

---

# Architecture Decision Records

| ADR | Status |
|------|--------|
| ADR-001 Business Domains independent of Infrastructure | ✅ |
| ADR-002 Long-running processes are event-driven | ✅ |
| ADR-003 Workers execute jobs, not business logic | ✅ |
| ADR-004 Modular Monolith first | ✅ |
| ADR-005 Vertical Slice Architecture | ✅ |

---

# Technical Debt

See `docs/architecture/roadmap/Technical Debt.md` for the tracked list
(auth simplicity, single AI provider, single DB — all intentional and
tracked, not accidental).

---

# Current Sprint

**Objective**

Complete Milestone 2 – Developer Tooling.

### Remaining

- Verify subcommands
- Developer workflow documentation
- Tooling review

---

# Next Milestone

Complete the Identity Domain implementation.

Priority order:

1. Value Objects
2. Entities
3. Aggregate Root
4. Domain Events
5. Repository Ports
6. Domain Services
7. Tests
8. Architecture Review

---

# Definition of Done

A milestone is complete when:

- All planned implementation is finished.
- Unit tests pass.
- MyPy passes.
- Ruff passes.
- Documentation is updated.
- Architecture remains consistent.
- `scripts.verify` passes successfully.

---

# Session History

Superseded by `LEARNING_LOG.md`, which carries this same history forward
with full session-by-session detail (newest entry first).

---