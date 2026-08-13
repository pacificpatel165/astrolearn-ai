"""
Analytics Domain — business logic (domains/ half of ADR-005's split).

No dependency on infrastructure or apps/ — pure domain code, same
boundary every other domain's `domains/*/src/` enforces. In particular,
this package never imports from `domains.identity` or
`domains.assessment` — `QuizAttempt` is built from plain values
(`learner_id: str`, `quiz_id: str`, `topic: str`) handed to it, not from
an `Identity` or a `Quiz`, same "own domain's aggregates take opaque
references, not another domain's objects" boundary
`domains.assessment.src.aggregates.Flashcard.source_fact_id` already
established.
"""
