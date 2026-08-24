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
      ┌─────────────┼─────────────┬───────────────┐
      ▼             ▼             ▼               ▼
  📖 Knowledge   🎓 Learning   📊 Analytics   💬 Conversation
      │             │                             │
      ▼             ▼                             │
  📝 Assessment ◄───┘                              │
      │                                            │
      ▼                                            ▼
🤖 AI Intelligence ◄───────────────────────────────┘
      │
      ▼
🌐 Integration
```

> **Revised 2026-08-14 (ADR-012):** the standalone "Question" domain
> shown in earlier revisions of this diagram was never actually built —
> question generation ended up owned by **AI Intelligence** (Milestone
> 8: `GenerateQuizQuestion`/`GenerateFlashcardFront`), called into by
> **Assessment**, exactly the collaborator pattern this doc already
> described for it, just without a separate domain of its own. This
> revision removes "Question" from the diagram to match what's actually
> built, and adds **Conversation** (ADR-012) — chat history for the new
> open-query chatbot — as a fifth top-level domain.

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

## 💬 Conversation Domain

> **Added 2026-08-14 (ADR-012).**

Owns:

- Conversation history (multi-turn)
- Messages (learner questions, assistant answers)
- Answer provenance (Fact / Chunk / general-knowledge, per ADR-011's
  confidence guard)

Does not own: embedding, vector search, or LLM calls (AI Intelligence),
Document/Chunk content itself (Knowledge). Orchestrates across both —
same "coordinates without owning the other domain's data" role
Assessment already plays for Knowledge + AI Intelligence.

> Note: an earlier revision of this document described a standalone
> **Question** domain ("question generation," "question answering,"
> "similarity search," "difficulty classification"). That domain was
> never built — question generation ended up inside **AI Intelligence**
> (Milestone 8), called into by **Assessment**; "question answering"
> for open-ended queries is this new Conversation domain's job instead.
> Similarity search and difficulty classification remain undesigned —
> not scoped to any domain yet.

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
- Embedding generation (ADR-010; local `sentence-transformers` per
  ADR-013)
- Vector search execution over Qdrant, including the confidence guard
  (ADR-011 point 3, ADR-013)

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