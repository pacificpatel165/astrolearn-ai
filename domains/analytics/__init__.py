"""
Analytics Domain.

Owns learning-progress reporting — recording what a learner did (a
QuizAttempt: which Quiz, how many questions, how many correct) and
answering "show me progress" queries, both for the learner themselves
and for an Admin. See docs/architecture/domains/Domain Model.md's own
"Analytics Domain" section ("Owns: Reports, Dashboards, Learning
metrics, Usage insights") for this domain's place in the wider
bounded-context map.

Deliberately not Assessment's job, even though Assessment's own
Domain Model entry lists "Scoring" among its responsibilities
(Prashant, 2026-08-13): Assessment computes a score at generation/
answer time, but *recording that a learner completed a Quiz, with what
result, for later reporting* is a distinct concern from generating the
Quiz itself — same "Assessment -> Learning -> Analytics" flow
docs/architecture/domains/Domain Interactions.md's Example 2 already
sketches, with Analytics taking the reporting role directly for now
since the Learning Domain (progress tracking across topics/time) is
still unstarted on the roadmap.
"""
