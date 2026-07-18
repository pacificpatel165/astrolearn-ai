# ⚙️ Infrastructure Principles

---

# 🎯 Purpose

Infrastructure Principles define how reusable platform capabilities are designed and exposed.

---

## PP-11 — Infrastructure Through Abstractions

Business domains depend on abstractions, not implementations.

---

## PP-12 — Public Package Contracts

Infrastructure exposes package-level APIs only.

---

## PP-13 — Internal Modules Are Private

Implementation details must remain hidden.

---

## PP-14 — Explicit Composition

Application startup is responsible for wiring capabilities together.

---

## PP-15 — Acyclic Dependencies

Infrastructure capabilities must not create circular dependencies.

---

## PP-16 — Translate Third-party Exceptions

External exceptions are converted into AstroLearn exception types.

---

## PP-17 — Capability-specific Exception Hierarchies

Each infrastructure capability owns its own exception types.

---

# 📌 Summary

Infrastructure should be stable, replaceable, and technology-independent.