# 📚 Architecture Decision Records (ADR)

> **Version:** 1.0
> **Status:** Active

---

# 🎯 Purpose

Architecture Decision Records (ADRs) capture the significant architectural decisions made during the evolution of AstroLearn AI.

Each ADR records:

- The problem being solved
- The decision taken
- The rationale behind the decision
- The expected consequences
- The review point

Together, these records provide a historical log of why the architecture evolved in its current direction.

---

# 📖 ADR Lifecycle

```text
Identify Problem
        │
        ▼
Evaluate Alternatives
        │
        ▼
Select Architecture Decision
        │
        ▼
Document ADR
        │
        ▼
Implement
        │
        ▼
Review Later
```

---

# 🏛️ ADR Categories

The Architecture Decision Records are grouped into the following categories:

| Category | ADRs | Purpose |
|----------|------|---------|
| **Foundation** | ADR-001 → ADR-004 | Establish the architectural philosophy and long-term direction of AstroLearn AI. |
| **Structural** | ADR-005 → ADR-006 | Define how the codebase and business capabilities are organized. |
| **Infrastructure** | ADR-007 → ADR-008 | Govern the design and interaction of infrastructure capabilities. |
| **Domain Modeling** | ADR-009 → ADR-013 | Record decisions about a specific domain's internal model, where it diverges from earlier planning docs. |

This categorization helps contributors understand which decisions define the project's core architecture and which refine its implementation.

---

# 📋 ADR Index

| ADR | Title | Status |
|------|-------|--------|
| ADR-001 | Business Domains Depend on Abstractions | ✅ Accepted |
| ADR-002 | Long-running Workflows are Event-Driven | ✅ Accepted |
| ADR-003 | Background Workers Execute Jobs | ✅ Accepted |
| ADR-004 | Modular Monolith First | ✅ Accepted |
| ADR-005 | Vertical Slice Architecture | ✅ Accepted |
| ADR-006 | Shared Kernel Only When Needed | ✅ Accepted |
| ADR-007 | Infrastructure Public Package Contracts | ✅ Accepted |
| ADR-008 | Infrastructure Exception Translation | ✅ Accepted |
| ADR-009 | Knowledge Domain Models Discrete Facts, Not Documents/Chunks | ✅ Accepted (refined same day) |
| ADR-010 | Knowledge Domain Adds a Document/Chunk Vertical for Open-Ended Query | ✅ Accepted |
| ADR-011 | Cross-Talk Between the Fact/Topic and Document/Chunk Verticals | ✅ Accepted |
| ADR-012 | A New Conversation Domain Owns Chat History | ✅ Accepted |
| ADR-013 | Document Processing Pipeline: Extraction, Chunking, and Async Indexing | ✅ Accepted |

---

# 📌 ADR Status Definitions

| Status | Meaning |
|----------|---------|
| Proposed | Under discussion |
| Accepted | Approved and implemented |
| Deprecated | Replaced by another ADR |
| Superseded | Replaced by a newer decision |

---

# 🔄 Review Policy

ADRs are living documents.

They should only change when a new architectural decision supersedes the previous one.

Implementation details should **not** modify historical decisions.

---

# 📚 References

- Architecture Baseline
- Platform Principles
- Infrastructure Architecture