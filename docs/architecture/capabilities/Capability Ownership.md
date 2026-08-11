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
| ❓ Question | Questions, Answers | Learning Progress |
| 🎓 Learning | Study Plans, Sessions | Authentication |
| 📝 Assessment | Quizzes, Flashcards | Knowledge Storage |
| 🤖 AI Intelligence | AI Workflows | Business Data |
| 📊 Analytics | Metrics, Reports | User Authentication |
| 🌐 Integration | External APIs | Internal Business Rules |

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