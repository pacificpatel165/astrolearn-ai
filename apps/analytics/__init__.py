"""Analytics application layer.

Orchestrates the Analytics domain's own aggregate (`QuizAttempt`) only —
unlike `apps/assessment`, this package does not need to reach into any
other domain's `apps/` layer, since recording an attempt takes already-
computed values (learner_id, quiz_id, topic, total_questions,
correct_count) rather than generating anything itself.
"""
