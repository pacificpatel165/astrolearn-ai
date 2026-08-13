"""QuizMustHaveAtLeastOneQuestionError."""

from __future__ import annotations

from .assessment_exceptions import AssessmentDomainError


class QuizMustHaveAtLeastOneQuestionError(AssessmentDomainError):
    """Raised when constructing a Quiz with zero questions.

    A Quiz with no questions isn't a smaller quiz — it's not a quiz at
    all. Same "not a smaller version of the thing, just not the thing"
    reasoning `IdentityMustHaveAtLeastOneRoleError` already established
    for Identity. Flashcard has no equivalent: it's a single card per
    aggregate (Batch-01's confirmed design), not a collection, so
    "zero" isn't a state a Flashcard can even be in.
    """
