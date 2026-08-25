"""
Conversation Application — orchestration/use cases (apps/ half of
ADR-005's split). Depends on domains/conversation/'s ports and, once a
real adapter exists, infrastructure — never the reverse.

Like `apps/assessment`, this is a package whose one real use case
(`AskQuestion`) reaches into *other* domains' application layers at
once — `apps.ai_intelligence.composition` (embed the question, search
Qdrant, call the LLM) and Knowledge's own `FactRepository`/
`ChunkRepository` (resolve a search hit's bare id back into real
content) — rather than staying within Conversation's own domain. This
is the "the one place that answers a question" role ADR-012's own
Rationale describes: Conversation owns `Conversation`/`Message`
persistence only, it does not embed, search, or call the LLM itself —
`AskQuestion` is the orchestrator that does, the same division of
labor `apps/assessment`'s own docstring already establishes for
"which package is allowed to reach across domain boundaries."
"""
