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
| Document Processing | 📖 Knowledge |
| Embedding Generation | 🤖 AI Intelligence |
| Knowledge Search | 📖 Knowledge |
| Question Generation | ❓ Question |
| AI Question Answering | ❓ Question |
| Learning Plans | 🎓 Learning |
| Progress Tracking | 🎓 Learning |
| Quiz Generation | 📝 Assessment |
| Flashcards | 📝 Assessment |
| Learning Reports | 📊 Analytics |
| NASA Integration | 🌐 Integration |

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