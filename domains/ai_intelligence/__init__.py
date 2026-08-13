"""
AI Intelligence Domain.

Owns the capability to generate text from a prompt via an LLM provider
(Groq/Gemini) — the shared capability Assessment (Quiz/Flashcard
generation) will call. No aggregates, no persistence: unlike Identity/
Knowledge, this domain owns no state of its own, only an outbound port
to an external service. See docs/architecture/domains/Domain Model.md
for this domain's place in the wider bounded-context map, and
docs/development/MASTER_PROGRESS.md's Batch-01 entry for why this
domain's shape (ports/, not repositories/; no value objects yet) departs
from Identity's/Knowledge's.
"""
