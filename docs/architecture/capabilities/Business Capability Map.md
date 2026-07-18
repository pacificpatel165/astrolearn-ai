# 📦 Business Capability Map

---

# 🎯 Purpose

This document defines the core business capabilities of AstroLearn AI.

Business capabilities describe **what the platform does**, independent of technology, implementation, or organizational structure.

Unlike services or modules, capabilities remain stable even as the underlying implementation evolves.

---

# 🌍 Capability Overview

AstroLearn AI is organized around a set of business capabilities that collectively deliver an intelligent educational platform.

```text
                         AstroLearn AI

 ┌────────────────────────────────────────────────────────────┐
 │                    Business Capabilities                   │
 └────────────────────────────────────────────────────────────┘

 Identity
      │
      ├──────────────┐
      ▼              ▼
 Knowledge      Learning
      │              │
      ▼              ▼
 Question      Assessment
      │              │
      └──────┬───────┘
             ▼
        AI Intelligence
             │
             ▼
        Analytics
             │
             ▼
        Integration
```

---

# 📚 Core Capabilities

## 👤 Identity

Responsible for:

- User accounts
- Authentication
- Authorization
- User preferences
- Profiles

---

## 📖 Knowledge

Responsible for:

- Documents
- Knowledge ingestion
- Knowledge indexing
- Search
- Knowledge organization

---

## ❓ Question

Responsible for:

- Question generation
- Question answering
- Similar question retrieval
- Difficulty classification

---

## 🎓 Learning

Responsible for:

- Learning plans
- Learning sessions
- Progress tracking
- Personalized recommendations

---

## 📝 Assessment

Responsible for:

- Quizzes
- Flashcards
- Practice tests
- Performance evaluation

---

## 🤖 AI Intelligence

Responsible for:

- LLM integration
- Prompt orchestration
- AI workflows
- Explanation generation
- Summarization

---

## 📊 Analytics

Responsible for:

- Learning analytics
- Usage metrics
- Progress reporting
- Platform insights

---

## 🌐 Integration

Responsible for:

- NASA APIs
- External educational sources
- Import/Export
- Future third-party integrations

---

# 🔄 Capability Relationships

Capabilities collaborate while maintaining independent ownership.

```text
Identity
      │
      ▼
Learning
      │
      ▼
Assessment
      ▲
      │
Question
      ▲
      │
Knowledge
      │
      ▼
AI Intelligence
```

---

# 🎯 Design Principles

Every capability should:

- Own its business logic.
- Own its data.
- Expose clear interfaces.
- Avoid implementation leakage.
- Remain independently evolvable.

---

# 🚀 Future Capabilities

Potential future additions include:

- Gamification
- Community
- Collaboration
- Notifications
- Marketplace
- Administration

---

# ✅ Summary

Business capabilities define the functional boundaries of AstroLearn AI and serve as the foundation for domain modeling, implementation planning, and future scalability.