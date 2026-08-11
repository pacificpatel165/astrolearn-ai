# 🔄 Domain Interactions

> **Version:** 1.0

---

# 🎯 Purpose

This document describes how domains collaborate during business workflows.

Interactions describe cooperation—not ownership.

---

# 📚 Example 1

## User asks a question (open-ended, RAG) — ADR-010, refined by ADR-011

```text
User (chat/query box)
 │  free-text astronomy question
 ▼
Question              — owns "AI Question Answering"
 │  forwards the question
 ▼
AI Intelligence        — embeds the question into a vector
 │
 ▼
Vector DB               — similarity search across BOTH indexed
 │                         Facts and Chunks (ADR-011, point 4) —
 │                         a Fact hit and a Chunk hit are tagged by
 │                         source type so the caller knows which
 ▼
AI Intelligence
 │  confidence guard (ADR-011, point 3): if the best match's
 │  similarity score is below threshold, skip the LLM call and
 │  return "not enough information" instead of composing a guess
 │
 │  otherwise: builds a RAG prompt from whatever was retrieved,
 │  calls the LLM (Groq/Gemini)
 ▼
Question
 │  returns the answer, tagged by confidence:
 │    - "Fact" source → guaranteed-correct, curated
 │    - "Chunk" source → LLM-composed from retrieved content
 ▼
User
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

## Knowledge ingestion (Document → Chunk → embedding) — ADR-010

```text
Admin (GUI, upload) / Integration (external source, future)
 │  a Document (article, textbook excerpt, NASA content, ...)
 ▼
Knowledge                — owns Document/Chunk
 │  splits the Document into Chunks (chunking strategy TBD
 │  at Vertical B's own Batch-01 design)
 ▼
AI Intelligence
 │  embeds each Chunk into a vector (and each Fact — see
 │  Example 1's prerequisite note, ADR-011 point 4)
 ▼
Vector DB
 │  stores the vectors, indexed and tagged by source type
 │  (Fact vs. Chunk), ready for Example 1's similarity search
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