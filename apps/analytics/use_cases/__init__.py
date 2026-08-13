"""Analytics use cases: RecordQuizAttempt, ListMyQuizAttempts, ListAllQuizAttempts."""

from .list_all_quiz_attempts import ListAllQuizAttempts, ListAllQuizAttemptsResult
from .list_my_quiz_attempts import (
    ListMyQuizAttempts,
    ListMyQuizAttemptsRequest,
    ListMyQuizAttemptsResult,
)
from .record_quiz_attempt import (
    RecordQuizAttempt,
    RecordQuizAttemptRequest,
    RecordQuizAttemptResult,
)

__all__ = [
    "ListAllQuizAttempts",
    "ListAllQuizAttemptsResult",
    "ListMyQuizAttempts",
    "ListMyQuizAttemptsRequest",
    "ListMyQuizAttemptsResult",
    "RecordQuizAttempt",
    "RecordQuizAttemptRequest",
    "RecordQuizAttemptResult",
]
