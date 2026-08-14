"""End-to-end test for GetAllStudentsProgress, wired against in-memory
fakes for both Analytics's own repository and Identity's own
ListAllIdentities — the first apps/analytics test that wires a second
domain's real use case, same shape `apps/assessment`'s own end-to-end
tests already use for Knowledge/AI Intelligence.
"""

from __future__ import annotations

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

from apps.analytics.use_cases import GetAllStudentsProgress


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
    *, attempt_repository: InMemoryQuizAttemptRepository, identity_repository
) -> GetAllStudentsProgress:
    return GetAllStudentsProgress(
        repository=attempt_repository,
        list_all_identities=ListAllIdentities(repository=identity_repository),
    )


class TestGetAllStudentsProgress:
    def test_groups_attempts_by_student_and_topic(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        student = _identity("student@example.com")
        identity_repository.save(student)

        attempt_repository = InMemoryQuizAttemptRepository()
        # 4/4 = 100% -> passed
        attempt_repository.save(
            _attempt(str(student.id), topic="Mars", total_questions=4, correct_count=4)
        )
        # 1/4 = 25% -> failed
        attempt_repository.save(
            _attempt(str(student.id), topic="Mars", total_questions=4, correct_count=1)
        )
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute()

        assert len(result.students) == 1
        row = result.students[0]
        assert row.student_email == "student@example.com"
        assert row.topic == "Mars"
        assert row.attempted == 2
        assert row.passed == 1
        assert row.failed == 1

    def test_produces_one_row_per_student_topic_pair(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        first_student = _identity("first@example.com")
        second_student = _identity("second@example.com")
        identity_repository.save(first_student)
        identity_repository.save(second_student)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(first_student.id), topic="Mars"))
        attempt_repository.save(_attempt(str(first_student.id), topic="Jupiter"))
        attempt_repository.save(_attempt(str(second_student.id), topic="Mars"))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute()

        keys = {(row.student_email, row.topic) for row in result.students}
        assert keys == {
            ("first@example.com", "Mars"),
            ("first@example.com", "Jupiter"),
            ("second@example.com", "Mars"),
        }

    def test_falls_back_to_the_raw_learner_id_when_no_matching_identity(self) -> None:
        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt("a-deleted-learner-id", topic="Mars"))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=InMemoryIdentityRepository(),
        )

        result = use_case.execute()

        assert result.students[0].student_email == "a-deleted-learner-id"

    def test_returns_empty_list_when_nothing_recorded(self) -> None:
        use_case = _make_use_case(
            attempt_repository=InMemoryQuizAttemptRepository(),
            identity_repository=InMemoryIdentityRepository(),
        )

        result = use_case.execute()

        assert result.students == []
