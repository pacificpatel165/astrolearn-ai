"""Analytics application layer.

Orchestrates the Analytics domain's own aggregate (`QuizAttempt`).
Recording/listing/grouping a learner's own attempts (`RecordQuizAttempt`,
`ListMyQuizAttempts`, `ListAllQuizAttempts`, `GetMyProgressByTopic`)
takes already-computed values and needs nothing from another domain.

Batch D's `GetAllStudentsProgress` is the one exception: an Admin-facing
view needs a display email per student, which means reaching into
Identity's own `apps/identity` use cases — the same "the one place
allowed to talk to both domains" pattern `apps/assessment/__init__.py`
already documents for Knowledge/AI Intelligence, now also true here for
exactly this one use case.
"""
