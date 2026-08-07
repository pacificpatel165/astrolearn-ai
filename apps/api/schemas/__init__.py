"""Pydantic request/response schemas for the HTTP API.

Deliberately separate from the use cases' own Request/Result dataclasses
(apps/identity/use_cases/) even though today's first schema is nearly a
mirror of RegisterIdentityRequest — an HTTP contract and a use case's
input are different things that happen to look alike right now. Pydantic
validation (email format, field presence) belongs at this boundary;
domain rules (password policy, uniqueness) stay in the domain, enforced
the same way whether the caller is this API, a script, or a future test.
"""
