"""End-to-end test for GetAllStudentsProgress, wired against in-memory
fakes for both Analytics's own repository and Identity's own
ListAllIdentities — the first apps/analytics test that wires a second
domain's real use case, same shape `apps/assessment`'s own end-to-end
tests already use for Knowledge/AI Intelligence.

Session 3, Batch 14: result shape changed from a flat list of
(student, topic) rows to `StudentProgressGroup`s (paged by student),
plus filter/sort tests for the new `GetAllStudentsProgressRequest`.
"""

from __future__ import annotations

from apps.analytics.use_cases import (
    GetAllStudentsProgress,
    GetAllStudentsProgressRequest,
)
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
        group = result.students[0]
        assert group.student_email == "student@example.com"
        assert len(group.topics) == 1
        assert group.topics[0].topic == "Mars"
        assert group.total_attempted == 2
        assert group.total_passed == 1
        assert group.total_failed == 1

    def test_one_group_per_student_with_all_their_topics_nested(self) -> None:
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

        assert {group.student_email for group in result.students} == {
            "first@example.com",
            "second@example.com",
        }
        first_group = next(
            group
            for group in result.students
            if group.student_email == "first@example.com"
        )
        assert {topic.topic for topic in first_group.topics} == {"Mars", "Jupiter"}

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
        assert result.total_items == 0
        assert result.total_pages == 0

    def test_topic_filter_drops_students_with_no_matching_topic(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        first_student = _identity("first@example.com")
        second_student = _identity("second@example.com")
        identity_repository.save(first_student)
        identity_repository.save(second_student)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(first_student.id), topic="Mars"))
        attempt_repository.save(_attempt(str(second_student.id), topic="Jupiter"))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute(GetAllStudentsProgressRequest(topic="Mars"))

        assert [group.student_email for group in result.students] == [
            "first@example.com"
        ]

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

        result = use_case.execute(
            GetAllStudentsProgressRequest(student_email="PRASHANT")
        )

        assert [group.student_email for group in result.students] == [
            "prashant@example.com"
        ]

    def test_sorts_by_student_email_ascending_by_default(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        zed = _identity("zed@example.com")
        amy = _identity("amy@example.com")
        identity_repository.save(zed)
        identity_repository.save(amy)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(zed.id)))
        attempt_repository.save(_attempt(str(amy.id)))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute()

        assert [group.student_email for group in result.students] == [
            "amy@example.com",
            "zed@example.com",
        ]

    def test_sort_dir_desc_reverses_the_order(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        zed = _identity("zed@example.com")
        amy = _identity("amy@example.com")
        identity_repository.save(zed)
        identity_repository.save(amy)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(zed.id)))
        attempt_repository.save(_attempt(str(amy.id)))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        result = use_case.execute(GetAllStudentsProgressRequest(sort_dir="desc"))

        assert [group.student_email for group in result.students] == [
            "zed@example.com",
            "amy@example.com",
        ]

    def test_pages_by_student_never_splitting_one_students_topics(self) -> None:
        identity_repository = InMemoryIdentityRepository()
        amy = _identity("amy@example.com")
        bob = _identity("bob@example.com")
        identity_repository.save(amy)
        identity_repository.save(bob)

        attempt_repository = InMemoryQuizAttemptRepository()
        attempt_repository.save(_attempt(str(amy.id), topic="Mars"))
        attempt_repository.save(_attempt(str(amy.id), topic="Jupiter"))
        attempt_repository.save(_attempt(str(bob.id), topic="Mars"))
        use_case = _make_use_case(
            attempt_repository=attempt_repository,
            identity_repository=identity_repository,
        )

        first_page = use_case.execute(
            GetAllStudentsProgressRequest(page=1, page_size=1)
        )
        second_page = use_case.execute(
            GetAllStudentsProgressRequest(page=2, page_size=1)
        )

        assert first_page.total_items == 2
        assert first_page.total_pages == 2
        assert len(first_page.students) == 1
        assert len(first_page.students[0].topics) == 2  # amy's two topics stay together
        assert len(second_page.students) == 1
        assert second_page.students[0].student_email == "bob@example.com"
