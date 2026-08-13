"""
Assessment Domain — business logic (domains/ half of ADR-005's split).

No dependency on infrastructure or apps/ — pure domain code, same
boundary Identity's/Knowledge's own `domains/*/src/` enforce. In
particular, this package never imports from `domains.knowledge` or
`domains.ai_intelligence` — Quiz/Flashcard are built from plain values
(str, list[str]) handed to them, not from a `Fact` or an LLM response.
Bridging those other two domains is `apps/assessment`'s job (see that
package's own `__init__.py`).
"""
