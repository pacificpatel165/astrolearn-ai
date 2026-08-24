# 👥 Capability Ownership

---

# 🎯 Purpose

This document defines ownership boundaries for each business capability.

Ownership ensures that responsibilities remain clear and that each capability evolves independently without unnecessary coupling.

---

# 📦 Ownership Matrix

| Capability | Owns | Does Not Own |
|------------|------|--------------|
| 👤 Identity | Users, Authentication, Roles | Learning, Questions |
| 📖 Knowledge | Facts, Topics, Documents, Chunks, Metadata | User Profiles, Embeddings/Vector Search (AI Intelligence) |
| 🎓 Learning | Study Plans, Sessions | Authentication |
| 📝 Assessment | Quizzes, Flashcards | Knowledge Storage |
| 🤖 AI Intelligence | AI Workflows, Embedding Generation, Vector Search, Confidence Guard | Business Data, Conversation History |
| 📊 Analytics | Metrics, Reports | User Authentication |
| 💬 Conversation | Conversation/Message History, Answer Provenance | Embeddings, Vector Search, LLM Calls (AI Intelligence) |
| 🌐 Integration | External APIs | Internal Business Rules |

> **Revised 2026-08-14 (ADR-012):** removed the "❓ Question" row — that
> capability was never built as its own domain; its intended scope
> split between AI Intelligence (question generation) and the new
> Conversation row (open-ended question answering). Added Conversation
> and expanded AI Intelligence's row to name embeddings/vector search
> explicitly (ADR-010, ADR-013), which this table previously left
> implicit.

---

# 📌 Ownership Principles

Every capability should:

✅ Own its own business rules

✅ Own its own persistence model

✅ Own its own APIs

✅ Own its own validations

❌ Never manipulate another capability's internal state directly.

---

# 🔄 Collaboration

Capabilities collaborate through public interfaces.

```text
Capability A
      │
Public Interface
      │
      ▼
Capability B
```

Direct database access between capabilities is prohibited.

---

# 💡 Guideline

Ownership is based on **business responsibility**, not technical implementation.

Business responsibilities remain stable even when technologies change.

---

# ✅ Summary

Clear ownership boundaries reduce coupling, simplify maintenance, and support future service decomposition.