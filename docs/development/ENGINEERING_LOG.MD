# AstroLearn AI
# Engineering Log

> A lightweight engineering journal that captures major implementation
> milestones, important decisions, lessons learned, and next steps.
>
> Keep each entry concise (5–10 minutes maximum).


---

# Engineering Log

**Date:** 2026-07-21
**Project:** AstroLearn AI
**Batch:** Batch-02
**Session:** 02–03

---

## Objective

Completed unit testing for the `Identity` aggregate and established a reusable pytest fixture setup.

---

## Completed

### Identity Test Infrastructure
- Added shared `Identity` fixtures to `conftest.py`
- Added reusable fixtures:
  - `identity`
  - `active_identity`
  - `locked_identity`
  - `email`
  - `password_hash`
  - `admin_lock_metadata`
  - `system_lock_metadata`

### Aggregate State Tests
Created:

domains/identity/tests/aggregates/test_identity_state.py

Covered:
- Activate
- Disable
- Lock
- Unlock
- Record Login
- Invalid state transitions
- No-op behaviors

### Aggregate Role Tests
Created:

domains/identity/tests/aggregates/test_identity_roles.py

Covered:
- Assign Role
- Revoke Role
- Duplicate assignment
- Unknown role removal
- Last role validation
- Immutable role collection

### Aggregate Validation Tests
Created:

domains/identity/tests/aggregates/test_identity_validation.py

Covered:
- Empty role validation
- Lock metadata invariant
- Invalid state construction
- Login validation
- Aggregate invariants
- Defensive copying
- Duplicate operations

---

## Issues Encountered

- `identity` fixture not found during pytest execution.
- Root cause:
  - `conftest.py` only contained `Role` and `Permission` fixtures.
- Resolution:
  - Extended `conftest.py` with reusable `Identity` fixtures.
  - Updated `PasswordHash.from_hash()` to `PasswordHash.from_string()` to match implementation.

---

## Result

✅ Identity aggregate tests are now passing.

Current test coverage includes:
- Aggregate lifecycle
- Role management
- Aggregate invariants
- State transitions

---

## Lessons Learned

- Shared pytest fixtures should be created before writing aggregate tests.
- Keep tests focused on business behavior instead of implementation details.
- Verify no-op operations do not modify version or timestamps.
- Reuse fixtures to reduce duplication and improve readability.

---

## Next Session (Batch-02 / Session-04)

Production review of `Identity` aggregate:

- Review aggregate API
- Review invariants
- Review encapsulation
- Review test coverage
- Identify production improvements
- Finalize Batch-02

---
# 2026-07-20

## Session – Identity Domain: Role Entity

### Objectives
- Implement Role entity.
- Apply DDD entity design.
- Add comprehensive unit tests.
- Improve shared pytest fixtures.

### Completed
- Added remaining Identity Domain Value Objects.
- Implemented `Permission` entity with business behaviors and tests.
- Implemented `Role` entity with permission management and tests.
- Introduced shared pytest fixtures using `conftest.py`.
- Achieved clean Ruff, MyPy and Pytest validation.

### Engineering Decisions
- Entities use identity-based equality.
- Defensive copying for mutable collections.
- Expose permissions as frozenset.
- Idempotent permission assignment.
- Shared fixtures remain in conftest.py to satisfy Ruff.

### Lessons Learned
- Difference between Entity and Value Object.
- Why entities should not expose mutable collections.
- Why defensive copying protects aggregate consistency.
- Why pytest discovers fixtures through conftest.py.

---
# 2026-07-20

## Milestone

**Project Documentation & Planning**

### Completed

- Created `IMPLEMENTATION_ROADMAP.md`.
- Created `DEVELOPER_WORKFLOW.md`.
- Introduced daily `ENGINEERING_LOG.md`.
- Defined milestone-driven development workflow.

### Engineering Decisions

- Follow the implementation roadmap before writing new code.
- Treat documentation as part of the Definition of Done.
- Maintain a daily engineering log to preserve project context.

### Next

- Complete `verify.py` subcommands.
- Finish Milestone 2 (Developer Tooling).
- Continue with Identity Domain implementation.

---
# 2026-07-19

## Milestone

**Milestone 2 – Developer Tooling**

### Completed

- Refactored `scripts.verify` into a cleaner structure.
- Added shared `scripts/common.py`.
- Added centralized `scripts/constants.py`.
- Implemented `scripts/format.py`.
- Implemented `scripts/clean.py`.
- Added colored terminal output using Colorama.
- Installed `types-colorama` for MyPy compatibility.

### Engineering Decisions

- Keep developer scripts small and focused.
- Separate formatting from verification.
- Centralize shared logic in `common.py`.
- Centralize terminal styling in `constants.py`.

### Lessons Learned

- Runtime libraries and MyPy stub packages are different.
- Verification should never modify source code.

### Next

- Implement verify.py subcommands.
- Create Developer Workflow documentation.
- Finalize Developer Tooling milestone.

---
