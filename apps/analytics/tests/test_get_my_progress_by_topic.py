"""End-to-end test for GetMyProgressByTopic, wired against the in-memory fake."""

from __future__ import annotations

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.tests.repositories.in_memory_quiz_attempt_repository import (
    InMemoryQuizAttemptRepository,
)

from apps.analytics.use_cases import GetMyProgressByTopic, GetMyProgressByTopicRequest


def _attempt(
    learner_id: str = "learner-1",
    topic: str = "Mars",
    total_questions: int = 4,
    correct_count: int = 3,
) -> QuizAttempt:
    return QuizAttempt.create(
        learner_id=learner_id,
        quiz_id="quiz-1",
        topic=topic,
        total_questions=total_questions,
        correct_count=correct_count,
    )


class TestGetMyProgressByTopic:
    def test_groups_attempts_by_topic(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        # 4/4 = 100% -> passed
        repository.save(_attempt(topic="Mars", total_questions=4, correct_count=4))
        # 1/4 = 25% -> failed
        repository.save(_attempt(topic="Mars", total_questions=4, correct_count=1))
        # 5/5 = 100% -> passed
        repository.save(_attempt(topic="Jupiter", total_questions=5, correct_count=5))
        use_case = GetMyProgressByTopic(repository=repository)

        result = use_case.execute(GetMyProgressByTopicRequest(learner_id="learner-1"))

        by_topic = {topic.topic: topic for topic in result.topics}
        assert by_topic["Mars"].attempted == 2
        assert by_topic["Mars"].passed == 1
        assert by_topic["Mars"].failed == 1
        assert by_topic["Jupiter"].attempted == 1
        assert by_topic["Jupiter"].passed == 1
        assert by_topic["Jupiter"].failed == 0

    def test_ignores_other_learners_attempts(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        repository.save(_attempt(learner_id="learner-1", topic="Mars"))
        repository.save(_attempt(learner_id="learner-2", topic="Mars"))
        use_case = GetMyProgressByTopic(repository=repository)

        result = use_case.execute(GetMyProgressByTopicRequest(learner_id="learner-1"))

        assert len(result.topics) == 1
        assert result.topics[0].attempted == 1

    def test_returns_empty_list_when_the_learner_has_no_attempts(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        use_case = GetMyProgressByTopic(repository=repository)

        result = use_case.execute(GetMyProgressByTopicRequest(learner_id="learner-1"))

        assert result.topics == []

    def test_topic_filter_scopes_to_just_that_topic(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        repository.save(_attempt(topic="Mars"))
        repository.save(_attempt(topic="Jupiter"))
        use_case = GetMyProgressByTopic(repository=repository)

        result = use_case.execute(
            GetMyProgressByTopicRequest(learner_id="learner-1", topic="Mars")
        )

        assert len(result.topics) == 1
        assert result.topics[0].topic == "Mars"

    def test_topic_filter_with_no_matching_attempts_returns_empty_list(self) -> None:
        repository = InMemoryQuizAttemptRepository()
        repository.save(_attempt(topic="Mars"))
        use_case = GetMyProgressByTopic(repository=repository)

        result = use_case.execute(
            GetMyProgressByTopicRequest(learner_id="learner-1", topic="Saturn")
        )

        assert result.topics == []
