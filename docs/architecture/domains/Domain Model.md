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

- Documents
- Chunks
- Knowledge organization
- Search metadata
- Knowledge lifecycle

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