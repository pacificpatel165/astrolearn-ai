# 🧩 Infrastructure Composition

---

# 🎯 Purpose

Define how infrastructure capabilities collaborate.

---

# 🏛️ Composition Model

```
Configuration
      │
      ▼
Logging
      │
      ▼
Persistence
      │
      ▼
Exceptions
      │
      ▼
Bootstrap
```

Dependencies are explicit and acyclic.

---

# 📌 Rules

- Package-level APIs only.
- Internal modules remain private.
- Circular dependencies are prohibited.
- Composition occurs during bootstrap.

---

# 🔗 Related ADRs

ADR-007

---

# 📚 Related Platform Principles

PP-15

PP-16

PP-17

PP-18

PP-19