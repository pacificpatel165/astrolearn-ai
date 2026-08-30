"""Analytics use cases: RecordQuizAttempt, ListMyQuizAttempts,
ListAllQuizAttempts, GetMyProgressByTopic, GetAllStudentsProgress.
"""

from .get_all_students_progress import (
    GetAllStudentsProgress,
    GetAllStudentsProgressRequest,
    GetAllStudentsProgressResult,
    StudentProgressGroup,
    StudentTopicRollup,
)
from .get_my_progress_by_topic import (
    GetMyProgressByTopic,
    GetMyProgressByTopicRequest,
    GetMyProgressByTopicResult,
    TopicProgress,
)
from .list_all_quiz_attempts import (
    ListAllQuizAttempts,
    ListAllQuizAttemptsRequest,
    ListAllQuizAttemptsResult,
    QuizAttemptRecord,
)
from .get_topic_pass_rates import (
    GetTopicPassRates,
    GetTopicPassRatesResult,
    TopicPassRate,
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
    "GetAllStudentsProgressRequest",
    "GetAllStudentsProgressResult",
    "GetMyProgressByTopic",
    "GetMyProgressByTopicRequest",
    "GetMyProgressByTopicResult",
    "GetTopicPassRates",
    "GetTopicPassRatesResult",
    "ListAllQuizAttempts",
    "ListAllQuizAttemptsRequest",
    "ListAllQuizAttemptsResult",
    "ListMyQuizAttempts",
    "ListMyQuizAttemptsRequest",
    "ListMyQuizAttemptsResult",
    "QuizAttemptRecord",
    "RecordQuizAttempt",
    "RecordQuizAttemptRequest",
    "RecordQuizAttemptResult",
    "StudentProgressGroup",
    "StudentTopicRollup",
    "TopicPassRate",
    "TopicProgress",
]
