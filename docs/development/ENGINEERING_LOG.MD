# AstroLearn AI
# Engineering Log

> A lightweight engineering journal that captures major implementation
> milestones, important decisions, lessons learned, and next steps.
>
> Keep each entry concise (5–10 minutes maximum).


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
