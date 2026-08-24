# 🔄 Domain Interactions

> **Version:** 1.0

---

# 🎯 Purpose

This document describes how domains collaborate during business workflows.

Interactions describe cooperation—not ownership.

---

# 📚 Example 1

## User asks a question (open-ended, multi-turn RAG chat) — ADR-010, refined by ADR-011, ADR-012, ADR-013

> **Revised 2026-08-14:** the "Question" domain this example originally
> named was never built (see `Domain Model.md`'s revision note). The
> real owner of a chat exchange is **Conversation** (ADR-012); this
> example also now reflects the confirmed general-knowledge fallback
> (ADR-013), which is a real departure from ADR-011's original
> "refuse and say not enough information" design.

```text
Learner (chat GUI)
 │  free-text astronomy question, in the context of an existing
 │  Conversation (multi-turn — prior Messages inform this turn)
 ▼
Conversation            — owns Conversation/Message history
 │  persists the learner's Message, forwards the question
 ▼
AI Intelligence          — embeds the question into a vector
 │
 ▼
Vector DB (Qdrant)        — similarity search across BOTH indexed
 │                          Facts and Chunks (ADR-011, point 4) —
 │                          a Fact hit and a Chunk hit are tagged by
 │                          source type so the caller knows which
 ▼
AI Intelligence
 │  confidence guard (ADR-011, point 3 / ADR-013): if the best
 │  match's similarity score is below threshold, skip the
 │  retrieval-grounded prompt and answer from the LLM's own general
 │  knowledge instead (confirmed 2026-08-14, ADR-013) — a departure
 │  from ADR-011's original "refuse" design, traded for a more
 │  helpful default
 │
 │  otherwise: builds a RAG prompt from whatever was retrieved,
 │  calls the LLM (Groq/Gemini)
 ▼
Conversation
 │  persists the assistant's Message, `answer_source` set to one of:
 │    - "fact"              → guaranteed-correct, curated
 │    - "chunk"              → LLM-composed from retrieved content
 │    - "general_knowledge"  → LLM's own knowledge, clearly labeled
 │                             as not sourced from ingested content
 ▼
Learner (chat GUI)
```

Prerequisite (runs ahead of time, not per-query): Knowledge ingests
Documents into Chunks (Example 3 below), and both Chunks *and* Facts get
embedded into the same vector index — Facts are cheap to embed (short,
already curated) and give this flow a "guaranteed correct" branch it
wouldn't otherwise have.

---

# 📚 Example 2

## User completes a quiz

```text
User
 │
 ▼
Assessment
 │
 ▼
Learning
 │
 ▼
Analytics
```

---

# 📚 Example 3

## Knowledge ingestion (Document → Chunk → embedding) — ADR-010, made concrete by ADR-013

> **Revised 2026-08-14:** chunking strategy and ingestion format,
> marked "TBD" in the original version of this example, are now
> decided (ADR-013) — grounded in a real NASA HTML page, not a
> hypothetical one. Processing is asynchronous (Celery/Redis) from the
> first batch, not deferred as a later optimization.

```text
Admin (GUI, upload — text / PDF / HTML)
 │  a Document (article, textbook excerpt, NASA content, ...)
 ▼
Knowledge                — owns Document/Chunk
 │  stores the raw file in MinIO, creates Document (status=pending),
 │  enqueues a Celery task, returns 202 Accepted immediately
 ▼
Celery worker (background — ADR-002, ADR-003: thin wrapper, no
 │  business logic of its own)
 │  calls Knowledge's own ProcessDocument use case:
 │    extract (trafilatura for HTML, pypdf for PDF, as-is for text)
 │    → chunk (~500 tokens, 50-100 overlap)
 │    → Document.status = "ready" (or "failed" + error_message)
 ▼
AI Intelligence
 │  embeds each Chunk into a vector, locally (sentence-transformers,
 │  CPU, ADR-013) — and each Fact — see Example 1's prerequisite
 │  note, ADR-011 point 4
 ▼
Vector DB (Qdrant)
 │  stores the vectors, payload tagged by source type (Fact vs.
 │  Chunk) + source_id + topic — never the content itself (Postgres
 │  stays the source of truth) — ready for Example 1's similarity
 │  search
```

---

# 📚 Example 4

## Generate Quiz / Flashcard from a Topic — ADR-009, refined by ADR-011

```text
Learner (GUI)
 │  "Generate Quiz" (or Flashcard) on Topic X
 ▼
Assessment              — owns Quiz/Flashcard
 │  check cache first (ADR-011, point 1): has a question already
 │  been generated for this Fact? if yes, reuse it, skip the LLM
 │
 │  cache miss → GET Facts for Topic X
 ▼
Knowledge                — owns Fact/Topic
 │  simple filtered lookup (find_by_topic) — no embeddings needed,
 │  Facts are already discrete and tagged
 ▼
Assessment
 │  for each Fact with no cached question:
 ▼
AI Intelligence
 │  LLM available → phrase the Fact as a question + distractors
 │  LLM unavailable/SKIP_LLM_CALLS (ADR-011, point 2) → templated
 │  fallback ("True or False: <fact.content>"), no LLM call at all
 ▼
Assessment
 │  persists the generated question, linked to its source Fact
 │  (this is what makes the next request for the same Fact a
 │  cache hit)
 ▼
Learner (GUI)
 │  answers; scored against the Fact's known-correct content —
 │  no LLM involved in scoring, ever
```

---

# 📚 Example 5

## Cross-talk between the two Knowledge verticals — ADR-011

The two verticals (Fact/Topic, Document/Chunk) don't just sit side by
side — each one's output can strengthen the other over time.

```text
                    ┌─────────────────────────┐
                    │   Fact / Topic vertical │
                    │  (curated, guaranteed-  │
                    │   correct, cheap to     │
                    │   look up)              │
                    └───────────┬─────────────┘
                                │
     embedded into the same    │    a good chat answer gets
     vector index as Chunks    │    "promoted" to a permanent
     (point 4) — open query    │    Fact by an Admin (point 5) —
     can hit a guaranteed-     │    future queries on that topic
     correct Fact, not just    │    become a guaranteed Fact hit
     an LLM-composed guess     │    instead of an LLM-composed one
                                ▼
                    ┌─────────────────────────┐
                    │ Document / Chunk vertical│
                    │  (broad coverage, needs  │
                    │   embeddings + retrieval,│
                    │   LLM-composed answers)  │
                    └─────────────────────────┘
```

Net effect over time: the more the open-query path gets used, the more
curated Facts accumulate (via promotion), which both improves future
open-query answers (more guaranteed hits) *and* grows the pool of
content available for Quiz/Flashcard generation — the two verticals
reinforce each other instead of duplicating effort.

---

# ⚠️ Important Rules

Domains collaborate.

Domains do not own each other's responsibilities.

---

# 📈 Future Evolution

Future releases may introduce:

- Domain Events
- Event Bus
- Distributed Messaging
- Service Extraction

without changing the business ownership model.

---

# ✅ Summary

Business workflows span multiple domains, but ownership always remains within the responsible domain.