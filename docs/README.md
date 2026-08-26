# 📚 AstroLearn AI Documentation Portal

> **Version:** 1.0
> **Status:** Foundation Complete

---

# Welcome

Welcome to the AstroLearn AI documentation.

This repository documents the architecture, engineering decisions, and development practices used to build AstroLearn AI. The documentation is organized to support different audiences, from new contributors to software architects.

Rather than describing only how the system works, these documents explain why it was designed this way.

> **Looking for the project overview, setup instructions, or a diagram of how the app actually works?** See the [root README](../README.md) — this page is the documentation *portal* (architecture library, ADRs, engineering standards), not the project's front door.
>
> **Looking for what's actually been built, and when?** See [`development/MASTER_PROGRESS.md`](development/MASTER_PROGRESS.md) — the single source of truth for implementation status, updated after every batch of work. The "Repository Evolution" table below predates that file and is kept only for the phase names it introduced.

---

# Documentation Philosophy

The documentation follows four guiding principles:

- **Architecture before implementation** – Design decisions are documented before production code is written.
- **Decisions over assumptions** – Significant architectural choices are captured through ADRs.
- **Living documentation** – Documentation evolves with the software.
- **Knowledge preservation** – Engineering knowledge should remain in the repository, not in conversations.

---

# Documentation Structure

## 🏛️ Architecture

Describes the system's design, business capabilities, architectural principles, and long-term vision.

```
architecture/
```

### Contents

- Vision
- Business Goals
- Success Metrics
- Capability Map
- Domain Architecture
- Infrastructure Architecture
- Architecture Decision Records (ADRs)
- Platform Principles
- Roadmap
- Reference Guide
- Architecture Handbook

**Recommended for:**

- Architects
- Technical Leads
- Contributors
- Reviewers

---

## ⚙️ Engineering

Documents how the project evolved and defines the engineering standards used throughout development.

```
engineering/
```

### Contents

- Engineering Handbook
- Engineering Journey
- Development Standards
- Git Workflow
- Coding Standards
- Documentation Standards
- Architecture Review Checklist

**Recommended for:**

- Developers
- Contributors
- Maintainers

---

# Recommended Reading Order

## 👋 New Contributor

1. This document
2. Architecture Handbook
3. Engineering Handbook
4. ADR README
5. Coding Standards

---

## 👨‍💻 Developer

1. Engineering Handbook
2. Coding Standards
3. Git Workflow
4. Architecture Principles
5. Relevant ADRs

---

## 🏛️ Software Architect

1. Product Vision
2. Business Goals
3. Capability Map
4. Domain Model
5. Context Map
6. ADR Collection
7. Platform Principles
8. Roadmap

---

## 🐞 Reviewer

1. Architecture Review Checklist
2. Relevant ADRs
3. Platform Principles
4. Coding Standards

---

# Documentation Relationships

```
Vision
    │
    ▼
Business Goals
    │
    ▼
Capabilities
    │
    ▼
Domains
    │
    ▼
Infrastructure
    │
    ▼
Architecture Decisions (ADRs)
    │
    ▼
Platform Principles
    │
    ▼
Engineering Standards
    │
    ▼
Production Code
```

---

# Repository Evolution

The project evolves through clearly defined engineering phases.

| Phase | Status |
|--------|--------|
| Architecture Foundation | ✅ Complete |
| Development Foundation | ✅ Complete |
| Infrastructure Foundation | ✅ Complete |
| Application Foundation | ✅ Complete |
| Domain Development | ✅ Complete — Identity, Knowledge, AI Intelligence, Conversation, Assessment, and Analytics domains are all implemented and wired end-to-end |
| AI Platform | ✅ Complete — retrieval-augmented chat (`/ask`), background Document processing, shared Fact/Chunk vector index, Promote-to-Fact curation workflow |

This table stopped being updated after the "Infrastructure Foundation" phase, well before most of the work described in [`development/MASTER_PROGRESS.md`](development/MASTER_PROGRESS.md) — corrected here rather than left silently wrong, since a phase table that undersells finished work is as misleading as one that oversells unfinished work. The Engineering Journey (below) documents each phase's own narrative, but for line-by-line implementation status, `MASTER_PROGRESS.md` is authoritative, not this table.

---

# How to Contribute

When making architectural or engineering changes:

1. Update the relevant documentation.
2. Create or revise an ADR if the decision changes system architecture.
3. Ensure engineering standards remain consistent.
4. Follow the Architecture Review Checklist before submitting changes.

---

# Documentation Maintenance

This documentation is intended to remain synchronized with the implementation.

When the software evolves:

- Update architecture documents if responsibilities change.
- Update ADRs when architectural decisions change.
- Extend the Engineering Journey after each completed milestone.
- Keep coding and documentation standards current.

---

# Guiding Principle

> **"Good software is built from good decisions. Great software remembers why those decisions were made."**

AstroLearn AI treats documentation as a core engineering asset rather than a project artifact.