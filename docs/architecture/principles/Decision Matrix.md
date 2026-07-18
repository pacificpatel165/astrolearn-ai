# 📊 Engineering Decision Matrix

---

# 🎯 Purpose

This matrix helps contributors quickly identify which Platform Principle applies to a particular design decision.

---

| Situation | Recommended Principle |
|------------|----------------------|
| Creating a new business capability | PP-03 — Vertical Slice Organization |
| Adding shared functionality | PP-05 — Evolution Over Perfection |
| Exposing infrastructure APIs | PP-12 — Public Package Contracts |
| Handling infrastructure failures | PP-16 — Translate Third-party Exceptions |
| Designing business logic | PP-08 — Business Logic Stays Inside Domains |
| Introducing asynchronous processing | ADR-002 — Event-driven Workflows |
| Adding background workers | ADR-003 — Workers Execute Jobs |
| Introducing a new infrastructure capability | PP-11 — Infrastructure Through Abstractions |
| Deciding between monolith and microservices | ADR-004 — Modular Monolith First |
| Organizing application startup | PP-14 — Explicit Composition |

---

# 💡 How to Use

Before implementing a new feature, identify the closest matching scenario in this matrix.

If no principle clearly applies, discuss the design before implementation. A new principle or ADR may be required.

---

# 📚 Related Documents

- Architecture Baseline
- ADR Collection
- Infrastructure Architecture