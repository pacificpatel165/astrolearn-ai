# 🏛️ Domain Model

> **Version:** 1.0

---

# 🎯 Purpose

This document defines the major business domains that compose AstroLearn AI.

A domain represents a cohesive business capability with clear ownership, responsibilities, and boundaries.

---

# 🌍 Domain Overview

```text
                    AstroLearn AI

        ┌───────────────────────────────┐
        │        Business Domains       │
        └───────────────────────────────┘

               👤 Identity
                    │
      ┌─────────────┼─────────────┐
      ▼             ▼             ▼
  📖 Knowledge   🎓 Learning   📊 Analytics
      │             │
      ▼             ▼
  ❓ Question   📝 Assessment
      │
      ▼
🤖 AI Intelligence
      │
      ▼
🌐 Integration
```

---

# 📦 Domain Responsibilities

## 👤 Identity Domain

Owns:

- User accounts
- Authentication
- Authorization
- Roles
- Preferences

---

## 📖 Knowledge Domain

Owns:

- Facts
- Topics (organizational tags)
- Documents
- Chunks
- Knowledge organization
- Search metadata
- Knowledge lifecycle

> **Revised 2026-08-11 (ADR-009, refined same day):** the Knowledge
> Domain is two coexisting verticals, not one model replacing the
> other.
>
> **Fact/Topic** (ADR-009) — a **Fact**
> (`domains/knowledge/src/aggregates/fact.py`) is one discrete,
> self-contained piece of astronomy knowledge, grouped under a
> free-text **Topic** tag. Built first (Batch-01), no file upload, no
> chunking. Serves Quiz/Flashcard generation, where a fixed,
> hand-curated unit of knowledge is exactly what's needed.
>
> **Document/Chunk** (ADR-010) — a **Document** is uploaded/ingested
> source content; a **Chunk** is a retrieval-sized slice of it. Serves
> open-ended learner queries ("ask any astronomy question"), which a
> fixed Fact list cannot answer on its own — only retrieval over
> ingested content scales to questions nobody pre-wrote a Fact for.
> Knowledge owns Document/Chunk storage and chunking; embedding
> generation and vector search are owned by **AI Intelligence** (same
> collaborator pattern as Question Generation), not Knowledge.
>
> ADR-009's original text said Documents/Chunks were "retired" — that
> was premature; ADR-009's own Refinement section and ADR-010 correct
> it. See both ADRs for full rationale.

---

## ❓ Question Domain

Owns:

- Question generation
- Question answering
- Similarity search
- Difficulty classification

---

## 🎓 Learning Domain

Owns:

- Study plans
- Learning sessions
- Progress
- Recommendations

---

## 📝 Assessment Domain

Owns:

- Quizzes
- Flashcards
- Practice tests
- Scoring

---

## 🤖 AI Intelligence Domain

Owns:

- Prompt orchestration
- AI workflows
- Explanation generation
- LLM interactions

---

## 📊 Analytics Domain

Owns:

- Reports
- Dashboards
- Learning metrics
- Usage insights

---

## 🌐 Integration Domain

Owns:

- NASA APIs
- External content
- Third-party integrations

---

# 🎯 Design Principles

Every domain should:

✅ Own its business logic

✅ Own its persistence

✅ Own its APIs

❌ Never own another domain's data.

---

# 💡 Key Observation

Domains represent business concepts.

They are **independent of infrastructure technologies** such as PostgreSQL, Redis, or Qdrant.