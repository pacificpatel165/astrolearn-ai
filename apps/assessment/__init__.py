"""
Assessment Application — orchestration/use cases (apps/ half of ADR-005's
split). Depends on domains/assessment/'s ports and, once a real adapter
exists, infrastructure — never the reverse.

This is the one application package in this codebase whose use cases
import from *two* other domains' application layers at once —
`apps.knowledge.use_cases.ListFactsByTopic` and
`apps.ai_intelligence.use_cases.GenerateQuizQuestion`/
`GenerateFlashcardFront` — rather than staying within a single domain.
Both of those use cases were explicitly built to take/return plain
values (str, list[str]) for exactly this reason (see their own
docstrings): Assessment is "the one place that talks to both domains"
docs/architecture/domains/Domain Interactions.md's Example 4 describes,
so it's the only package allowed to reach across two domains' apps/
layers like this.

No composition.py yet — same "nothing real to bind until a real
adapter exists" sequencing every other domain's application layer in
this codebase has followed (Knowledge through Batch-01, AI Intelligence
never needed one for a Session at all). Batch-01 only has
`InMemoryQuizRepository`/`InMemoryFlashcardRepository` test fakes.
"""
