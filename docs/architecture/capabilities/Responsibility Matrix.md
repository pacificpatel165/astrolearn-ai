# 📋 Responsibility Matrix

---

# 🎯 Purpose

This document maps major business responsibilities to their owning capabilities.

The matrix provides a quick reference for architectural decision-making and helps avoid overlapping responsibilities.

---

# 📊 Responsibility Matrix

| Responsibility | Owner |
|----------------|-------|
| User Registration | 👤 Identity |
| Authentication | 👤 Identity |
| Authorization | 👤 Identity |
| Fact Curation | 📖 Knowledge |
| Knowledge Upload | 📖 Knowledge |
| Document Processing (extraction, chunking) | 📖 Knowledge |
| Raw File Storage (MinIO) | 📖 Knowledge |
| Background Job Execution (Celery) | 📖 Knowledge (owns the `ProcessDocument` use case a worker calls — ADR-003) |
| Embedding Generation | 🤖 AI Intelligence |
| Vector Search + Confidence Guard | 🤖 AI Intelligence |
| Knowledge Search | 📖 Knowledge |
| Question Generation (Quiz/Flashcard) | 🤖 AI Intelligence |
| AI Question Answering (open-ended chat) | 💬 Conversation |
| Conversation History | 💬 Conversation |
| Learning Plans | 🎓 Learning |
| Progress Tracking | 🎓 Learning |
| Quiz Generation | 📝 Assessment |
| Flashcards | 📝 Assessment |
| Learning Reports | 📊 Analytics |
| NASA Integration | 🌐 Integration |

> **Revised 2026-08-14 (ADR-012, ADR-013):** "Question Generation" and
> "AI Question Answering" previously named a "❓ Question" owner that
> was never actually built (see `Domain Model.md`'s own revision note).
> Corrected to the real owners — AI Intelligence for generation
> (Milestone 8), the new Conversation domain for open-ended answering.
> Added rows for Document processing mechanics (extraction/chunking,
> raw file storage, background job execution) and vector search/
> confidence guard, all newly concrete as of ADR-013.

---

# ⚠️ Responsibility Rules

A responsibility should have **one primary owner**.

Other capabilities may collaborate, but ownership remains unique.

Example:

```
Question Generation

Owner:
Question

Collaborator:
AI Intelligence
```

The AI capability assists the Question capability but does not own question generation.

---

# 📈 Benefits

A clear responsibility matrix helps:

- Reduce ambiguity
- Avoid duplicated logic
- Improve maintainability
- Support future microservice extraction
- Simplify onboarding

---

# 💡 Architectural Rule

Ownership follows business capability boundaries—not implementation details or technology choices.

---

# ✅ Summary

The Responsibility Matrix provides a clear mapping between business responsibilities and capability ownership, ensuring consistent architectural decisions as the platform evolves.