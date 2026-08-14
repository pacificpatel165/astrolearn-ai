"""Tests for QuizAttempt.create()."""

from __future__ import annotations

import pytest

from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.src.events import QuizAttemptRecorded
from domains.analytics.src.exceptions import InvalidQuizAttemptError


def _make_attempt(
    learner_id: str = "learner-1",
    quiz_id: str = "quiz-1",
    topic: str = "Mars",
    total_questions: int = 4,
    correct_count: int = 3,
) -> QuizAttempt:
    return QuizAttempt.create(
        learner_id=learner_id,
        quiz_id=quiz_id,
        topic=topic,
        total_questions=total_questions,
        correct_count=correct_count,
    )


class TestQuizAttemptCreate:
    def test_assigns_a_new_id(self) -> None:
        first = _make_attempt()
        second = _make_attempt()

        assert first.id != second.id

    def test_stores_every_field(self) -> None:
        attempt = _make_attempt(
            learner_id="learner-42",
            quiz_id="quiz-7",
            topic="Jupiter",
            total_questions=5,
            correct_count=2,
        )

        assert attempt.learner_id == "learner-42"
        assert attempt.quiz_id == "quiz-7"
        assert attempt.topic == "Jupiter"
        assert attempt.total_questions == 5
        assert attempt.correct_count == 2

    def test_sets_completed_at(self) -> None:
        attempt = _make_attempt()

        assert attempt.completed_at is not None

    def test_computes_score_percentage(self) -> None:
        attempt = _make_attempt(total_questions=4, correct_count=3)

        assert attempt.score_percentage == 75

    def test_score_percentage_rounds_to_nearest_whole_number(self) -> None:
        attempt = _make_attempt(total_questions=3, correct_count=1)

        assert attempt.score_percentage == 33

    def test_records_quiz_attempt_recorded_event(self) -> None:
        attempt = _make_attempt()

        events = attempt.pull_domain_events()

        assert len(events) == 1
        assert isinstance(events[0], QuizAttemptRecorded)
        assert events[0].attempt_id == attempt.id
        assert events[0].correct_count == attempt.correct_count
        assert events[0].total_questions == attempt.total_questions

    def test_pull_domain_events_drains_the_list(self) -> None:
        attempt = _make_attempt()

        attempt.pull_domain_events()

        assert attempt.pull_domain_events() == []

    def test_raises_when_total_questions_is_zero(self) -> None:
        with pytest.raises(InvalidQuizAttemptError):
            _make_attempt(total_questions=0, correct_count=0)

    def test_raises_when_correct_count_exceeds_total_questions(self) -> None:
        with pytest.raises(InvalidQuizAttemptError):
            _make_attempt(total_questions=3, correct_count=4)

    def test_raises_when_correct_count_is_negative(self) -> None:
        with pytest.raises(InvalidQuizAttemptError):
            _make_attempt(total_questions=3, correct_count=-1)

    def test_allows_a_perfect_score(self) -> None:
        attempt = _make_attempt(total_questions=3, correct_count=3)

        assert attempt.score_percentage == 100

    def test_allows_a_zero_score(self) -> None:
        attempt = _make_attempt(total_questions=3, correct_count=0)

        assert attempt.score_percentage == 0

    def test_two_attempts_with_the_same_content_are_not_equal(self) -> None:
        """Equality is by identity, not value."""
        first = _make_attempt()
        second = _make_attempt()

        assert first != second


class TestQuizAttemptPassed:
    def test_passed_is_true_at_exactly_the_80_percent_threshold(self) -> None:
        attempt = _make_attempt(total_questions=5, correct_count=4)

        assert attempt.score_percentage == 80
        assert attempt.passed is True

    def test_passed_is_false_just_below_the_threshold(self) -> None:
        attempt = _make_attempt(total_questions=3, correct_count=2)

        assert attempt.score_percentage == 67
        assert attempt.passed is False

    def test_passed_is_true_for_a_perfect_score(self) -> None:
        attempt = _make_attempt(total_questions=3, correct_count=3)

        assert attempt.passed is True

    def test_passed_is_false_for_a_zero_score(self) -> None:
        attempt = _make_attempt(total_questions=3, correct_count=0)

        assert attempt.passed is False
