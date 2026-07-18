# 📝 Naming Conventions

---

# 🎯 Purpose

Consistent naming improves readability, discoverability, and maintainability.

---

## Packages

Use lowercase with underscores when necessary.

Example:

```text
knowledge_ingestion
learning_plan
```

---

## Classes

Use PascalCase.

Example:

```text
KnowledgeService
QuestionRepository
LearningProgress
```

---

## Functions

Use snake_case.

Example:

```python
generate_questions()
create_learning_plan()
```

---

## Constants

Use UPPER_CASE.

Example:

```python
DEFAULT_TIMEOUT
MAX_RETRIES
```

---

## Exceptions

Suffix with `Exception`.

Example:

```python
PersistenceException
ConfigurationException
```

---

## Interfaces / Abstract Types

Use descriptive names without implementation details.

Example:

```text
KnowledgeRepository
EmbeddingProvider
```

---

## Files

Use descriptive names reflecting business capabilities.

Avoid generic names such as:

- utils.py
- helper.py
- common.py

Prefer names like:

- question_generator.py
- learning_progress.py
- document_ingestion.py

---

# 📌 Principle

Names should describe business intent before technical implementation.