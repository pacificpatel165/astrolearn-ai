"""
Knowledge Application — orchestration/use cases (apps/ half of ADR-005's
split). Depends on domains/knowledge/'s ports and, once a real adapter
exists, infrastructure — never the reverse.

No composition.py yet: a composition root's whole job is binding *real*
adapters to the domain's ports, and there's nothing real to bind until a
SqlAlchemyFactRepository exists (deliberately deferred past this first
slice — see MASTER_PROGRESS.md's Knowledge Domain kickoff entry). Same
sequencing Identity's own composition.py followed (deferred through
Batch-07, then again until BcryptPasswordHasher existed).
"""
