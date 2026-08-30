"""Analytics use cases: RecordQuizAttempt, ListMyQuizAttempts,
ListAllQuizAttempts, GetMyProgressByTopic, GetAllStudentsProgress.
"""

from .get_all_students_progress import (
    GetAllStudentsProgress,
    GetAllStudentsProgressResult,
    StudentTopicProgress,
)
from .get_my_progress_by_topic import (
    GetMyProgressByTopic,
    GetMyProgressByTopicRequest,
    GetMyProgressByTopicResult,
    TopicProgress,
)
from .list_all_quiz_attempts import (
    ListAllQuizAttempts,
    ListAllQuizAttemptsResult,
    QuizAttemptRecord,
)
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
    "GetAllStudentsProgress",
    "GetAllStudentsProgressResult",
    "GetMyProgressByTopic",
    "GetMyProgressByTopicRequest",
    "GetMyProgressByTopicResult",
    "ListAllQuizAttempts",
    "ListAllQuizAttemptsResult",
    "ListMyQuizAttempts",
    "ListMyQuizAttemptsRequest",
    "ListMyQuizAttemptsResult",
    "QuizAttemptRecord",
    "RecordQuizAttempt",
    "RecordQuizAttemptRequest",
    "RecordQuizAttemptResult",
    "StudentTopicProgress",
    "TopicProgress",
]
