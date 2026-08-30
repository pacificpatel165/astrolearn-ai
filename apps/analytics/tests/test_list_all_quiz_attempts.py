"""End-to-end test for ListAllQuizAttempts, wired against in-memory
fakes for both Analytics's own repository and Identity's own
ListAllIdentities — same shape `test_get_all_students_progress.py`
already uses, since Batch 13 gave this use case the same cross-domain
dependency.

Session 3, Batch 14: filter/sort/page tests for the new
`ListAllQuizAttemptsRequest`.
"""

from __future__ import annotations

from apps.analytics.use_cases import ListAllQuizAttempts, ListAllQuizAttemptsRequest
from apps.identity.use_cases import ListAllIdentities
from domains.analytics.src.aggregates import QuizAttempt
from domains.analytics.tests.repositories.in_memory_quiz_attempt_repository import (
    InMemoryQuizAttemptRepository,
)
from domains.identity.src.aggregates import Identity
from domains.identity.src.entities.role import Role
from domains.identity.src.value_objects import (
    ActorType,
    Description,
    Email,
    PasswordHash,
    RoleName,
)
from domains.identity.tests.repositories.in_memory_identity_repository import (
    InMemoryIdentityRepository,
)


def _identity(email: str) -> Identity:
    student_role = Role.create(
        name=RoleName.from_string("Student"),
        description=Description.from_string("Self-registered learner."),
    )
    return Identity.create(
        email=Email.from_string(email),
        actor_type=ActorType.USER,
        password_hash=PasswordHash.from_string("irrelevant-hash"),
        roles={student_role},
    )


def _attempt(
    learner_id: str,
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


def _make_use_case(
    *,
    attempt_repository: InMemoryQuizAttemptRepository,
    identity_repository: InMemoryIdentityRepository,
) -> ListAllQuizAttempts:
    return ListAllQuizAttempts(
        repository=attempt_repository,
        list_all_identities=ListAllIdentities(repository=identity_repository),
    )


class TestListAllQuizAttempts:
    def test_returns_every_learners_attempts_with_email_attached(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        first_student = _identity("first@example.com")
        second_student = _identity("second@example.com")
        identity_repository.save(first_student)
        identity_repository.save(second_student)

        attempt_repository = InMemoryQuizAttemptRepository()
        first_attempt = _attempt(str(first_student.id))
        second_attempt = _attempt(str(second_student.id))
        attempt_repository.save(first_attempt)
        attempt_repository.save(second_attempt)
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute()

        assert {record.id for record in result.attempts} == {
            str(first_attempt.id),
            str(second_attempt.id),
        }
        assert {record.student_email for record in result.attempts} == {
            "first@example.com",
            "second@example.com",
        }

    def test_falls_back_to_the_raw_learner_id_when_no_matching_identity(self) -> None:
        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt("a-deleted-learner-id"))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=InMemoryIdentityRepository(),
        )

        result = use_case.execute()

        assert result.attempts[0].student_email == "a-deleted-learner-id"

    def test_returns_empty_list_when_nothing_recorded(self) -> None:
        use_case = _make_use_case(
            attempt_repository=InMemoryQuizAttemptRepository(),
            identity_repository=InMemoryIdentityRepository(),
        )

        result = use_case.execute()

        assert result.attempts == []
        assert result.total_items == 0
        assert result.total_pages == 0

    def test_topic_filter_narrows_to_exact_matches(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        student = _identity("student@example.com")
        identity_repository.save(student)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(student.id), topic="Mars"))
        attempt_repository.save(_attempt(str(student.id), topic="Jupiter"))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute(ListAllQuizAttemptsRequest(topic="Mars"))

        assert [record.topic for record in result.attempts] == ["Mars"]

    def test_passed_filter_narrows_to_matching_attempts(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        student = _identity("student@example.com")
        identity_repository.save(student)

        attempt_repository = InMemoryQuizAttemptRepository()
        # 4/4 = 100% -> passed
        attempt_repository.save(
            _attempt(str(student.id), total_questions=4, correct_count=4)
        )
        # 1/4 = 25% -> failed
        attempt_repository.save(
            _attempt(str(student.id), total_questions=4, correct_count=1)
        )
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute(ListAllQuizAttemptsRequest(passed=False))

        assert len(result.attempts) == 1
        assert result.attempts[0].passed is False

    def test_student_email_filter_is_a_case_insensitive_substring_match(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        matching = _identity("prashant@example.com")
        other = _identity("someone.else@example.com")
        identity_repository.save(matching)
        identity_repository.save(other)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(matching.id)))
        attempt_repository.save(_attempt(str(other.id)))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute(ListAllQuizAttemptsRequest(student_email="PRASHANT"))

        assert [record.student_email for record in result.attempts] == [
            "prashant@example.com"
        ]

    def test_sorts_by_completed_at_descending_by_default(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        student = _identity("student@example.com")
        identity_repository.save(student)

        attempt_repository = InMemoryQuizAttemptRepository()
        first_attempt = _attempt(str(student.id), topic="Mars")
        second_attempt = _attempt(str(student.id), topic="Jupiter")
        attempt_repository.save(first_attempt)
        attempt_repository.save(second_attempt)
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute()

        completed_at_values = [record.completed_at for record in result.attempts]
        assert completed_at_values == sorted(completed_at_values, reverse=True)

    def test_pages_the_attempt_list(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        student = _identity("student@example.com")
        identity_repository.save(student)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(student.id), topic="Mars"))
        attempt_repository.save(_attempt(str(student.id), topic="Jupiter"))
        attempt_repository.save(_attempt(str(student.id), topic="Saturn"))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        first_page = use_case.execute(ListAllQuizAttemptsRequest(page=1, page_size=2))
        second_page = use_case.execute(ListAllQuizAttemptsRequest(page=2, page_size=2))

        assert first_page.total_items == 3
        assert first_page.total_pages == 2
        assert len(first_page.attempts) == 2
        assert len(second_page.attempts) == 1
