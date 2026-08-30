"""Integration tests for the Analytics endpoints against a real FastAPI
app: `POST /analytics/quiz-attempts` (Batch B), the progress rollups
(Batch C/D), Session 3 Batch 13's raw `GET /analytics/quiz-attempts`
list, Batch 14's pagination/filtering/sorting, and Batch 15's
`GET /analytics/topic-pass-rates`. Same non-hermetic,
skip-if-Postgres-unreachable pattern as the other apps/api integration
tests; fixtures live in conftest.py.

Access: recording an attempt is open to any authenticated identity
(learner-facing, not curation); every Admin-facing read
(`students-progress`, the raw list, `topic-pass-rates`) is
`require_admin`-gated.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

_PASSWORD = "a-strong-password"


def _admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


def _login_a_fresh_student(client: TestClient, admin_token: str, *, email: str) -> str:
    """Same helper as test_assessment_endpoints.py's own — register +
    Admin-activate + log in a brand-new Student.
    """
    register_response = client.post(
        "/identities",
        json={
            "email": email,
            "password": _PASSWORD,
            "actor_type": "USER",
            "display_name": "Test User",
        },
    )
    assert register_response.status_code == 201, register_response.text
    identity_id = register_response.json()["id"]

    activate_response = client.post(
        f"/identities/{identity_id}/activate", headers=_admin_headers(admin_token)
    )
    assert activate_response.status_code == 200, activate_response.text

    login_response = client.post(
        "/identities/authenticate",
        json={"email": email, "password": _PASSWORD},
    )
    assert login_response.status_code == 200, login_response.text

    return login_response.json()["access_token"]


class TestRecordQuizAttemptEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.post(
            "/analytics/quiz-attempts",
            json={
                "quiz_id": "quiz-1",
                "topic": "Mars",
                "total_questions": 4,
                "correct_count": 3,
            },
        )

        assert response.status_code == 401

    def test_records_an_attempt_for_the_calling_identity(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="quiz.attempter@example.com"
        )

        response = client.post(
            "/analytics/quiz-attempts",
            json={
                "quiz_id": "quiz-1",
                "topic": "Mars",
                "total_questions": 5,
                "correct_count": 4,
            },
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 201, response.text
        body = response.json()
        assert body["topic"] == "Mars"
        assert body["total_questions"] == 5
        assert body["correct_count"] == 4
        assert body["score_percentage"] == 80
        assert body["passed"] is True

    def test_returns_passed_false_below_the_threshold(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="quiz.attempter.low@example.com"
        )

        response = client.post(
            "/analytics/quiz-attempts",
            json={
                "quiz_id": "quiz-1",
                "topic": "Mars",
                "total_questions": 4,
                "correct_count": 1,
            },
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 201, response.text
        assert response.json()["passed"] is False

    def test_returns_422_when_correct_count_exceeds_total_questions(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/analytics/quiz-attempts",
            json={
                "quiz_id": "quiz-1",
                "topic": "Mars",
                "total_questions": 3,
                "correct_count": 5,
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_rejects_an_empty_topic_with_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.post(
            "/analytics/quiz-attempts",
            json={
                "quiz_id": "quiz-1",
                "topic": "",
                "total_questions": 3,
                "correct_count": 1,
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422


def _record_attempt(
    client: TestClient,
    token: str,
    *,
    topic: str,
    total_questions: int,
    correct_count: int,
) -> None:
    response = client.post(
        "/analytics/quiz-attempts",
        json={
            "quiz_id": "quiz-1",
            "topic": topic,
            "total_questions": total_questions,
            "correct_count": correct_count,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201, response.text


class TestGetMyProgressEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/analytics/quiz-attempts/me/progress")

        assert response.status_code == 401

    def test_returns_empty_topics_when_nothing_recorded(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="progress.empty@example.com"
        )

        response = client.get(
            "/analytics/quiz-attempts/me/progress",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 200, response.text
        assert response.json()["topics"] == []


class TestGetAllStudentsProgressPagingFilterSort:
    """Session 3, Batch 14: pagination/filtering/sorting on
    GET /analytics/students-progress, which pages by student.
    """

    def test_topic_filter_narrows_the_result(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="progress.filter.topic@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )
        _record_attempt(
            client, student_token, topic="Jupiter", total_questions=4, correct_count=4
        )

        response = client.get(
            "/analytics/students-progress",
            params={"topic": "Mars", "student_email": "progress.filter.topic"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        groups = response.json()["students"]
        assert len(groups) == 1
        assert [topic["topic"] for topic in groups[0]["topics"]] == ["Mars"]

    def test_student_email_filter_narrows_the_result(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="progress.filter.email@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )

        response = client.get(
            "/analytics/students-progress",
            params={"student_email": "progress.filter.email"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        emails = {group["student_email"] for group in response.json()["students"]}
        assert emails == {"progress.filter.email@example.com"}

    def test_page_size_limits_results_and_reports_totals(
        self, client: TestClient, admin_token: str
    ) -> None:
        first_student = _login_a_fresh_student(
            client, admin_token, email="progress.page.first@example.com"
        )
        second_student = _login_a_fresh_student(
            client, admin_token, email="progress.page.second@example.com"
        )
        _record_attempt(
            client, first_student, topic="Mars", total_questions=4, correct_count=4
        )
        _record_attempt(
            client, second_student, topic="Mars", total_questions=4, correct_count=4
        )

        response = client.get(
            "/analytics/students-progress",
            params={
                "student_email": "progress.page.",
                "page": 1,
                "page_size": 1,
            },
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert len(body["students"]) == 1
        assert body["page"] == 1
        assert body["page_size"] == 1
        assert body["total_items"] == 2
        assert body["total_pages"] == 2

    def test_invalid_sort_by_returns_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            "/analytics/students-progress",
            params={"sort_by": "not-a-real-field"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422

    def test_page_size_above_the_maximum_returns_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            "/analytics/students-progress",
            params={"page_size": 1000},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422


class TestListAllQuizAttemptsPagingFilterSort:
    """Session 3, Batch 14: pagination/filtering/sorting on
    GET /analytics/quiz-attempts, which pages by row.
    """

    def test_passed_filter_narrows_the_result(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="attempts.filter.passed@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=1
        )

        response = client.get(
            "/analytics/quiz-attempts",
            params={"student_email": "attempts.filter.passed", "passed": "false"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        rows = response.json()["attempts"]
        assert len(rows) == 1
        assert rows[0]["passed"] is False

    def test_page_size_limits_results_and_reports_totals(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="attempts.page@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )
        _record_attempt(
            client, student_token, topic="Jupiter", total_questions=4, correct_count=4
        )

        response = client.get(
            "/analytics/quiz-attempts",
            params={"student_email": "attempts.page", "page": 1, "page_size": 1},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 200, response.text
        body = response.json()
        assert len(body["attempts"]) == 1
        assert body["page"] == 1
        assert body["page_size"] == 1
        assert body["total_items"] == 2
        assert body["total_pages"] == 2

    def test_invalid_sort_by_returns_422(
        self, client: TestClient, admin_token: str
    ) -> None:
        response = client.get(
            "/analytics/quiz-attempts",
            params={"sort_by": "not-a-real-field"},
            headers=_admin_headers(admin_token),
        )

        assert response.status_code == 422


class TestListAllQuizAttemptsEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/analytics/quiz-attempts")

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="quiz.attempts.list.nonadmin@example.com"
        )

        response = client.get(
            "/analytics/quiz-attempts",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403

    def test_returns_every_recorded_attempt_with_student_email(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="quiz.attempts.list.admin_view@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )

        response = client.get(
            "/analytics/quiz-attempts", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200, response.text
        rows = [
            row
            for row in response.json()["attempts"]
            if row["student_email"] == "quiz.attempts.list.admin_view@example.com"
        ]
        assert len(rows) == 1
        assert rows[0]["topic"] == "Mars"
        assert rows[0]["total_questions"] == 4
        assert rows[0]["correct_count"] == 4
        assert rows[0]["passed"] is True
        assert "id" in rows[0]
        assert "completed_at" in rows[0]


class TestGetAllStudentsProgressEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/analytics/students-progress")

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="students.progress.nonadmin@example.com"
        )

        response = client.get(
            "/analytics/students-progress",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403

    def test_groups_every_students_attempts_by_topic(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="students.progress.admin_view@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=1
        )

        response = client.get(
            "/analytics/students-progress", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200, response.text
        groups = [
            group
            for group in response.json()["students"]
            if group["student_email"] == "students.progress.admin_view@example.com"
        ]
        assert len(groups) == 1
        group = groups[0]
        assert group["total_attempted"] == 2
        assert group["total_passed"] == 1
        assert group["total_failed"] == 1
        assert [topic["topic"] for topic in group["topics"]] == ["Mars"]
        assert group["topics"][0]["attempted"] == 2

    def test_groups_recorded_attempts_by_topic(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="progress.grouped@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=1
        )

        response = client.get(
            "/analytics/quiz-attempts/me/progress",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 200, response.text
        topics = response.json()["topics"]
        assert len(topics) == 1
        assert topics[0]["topic"] == "Mars"
        assert topics[0]["attempted"] == 2
        assert topics[0]["passed"] == 1
        assert topics[0]["failed"] == 1

    def test_topic_query_param_scopes_the_result(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="progress.scoped@example.com"
        )
        _record_attempt(
            client, student_token, topic="Mars", total_questions=4, correct_count=4
        )
        _record_attempt(
            client, student_token, topic="Jupiter", total_questions=4, correct_count=4
        )

        response = client.get(
            "/analytics/quiz-attempts/me/progress",
            params={"topic": "Mars"},
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 200, response.text
        topics = response.json()["topics"]
        assert [t["topic"] for t in topics] == ["Mars"]

    def test_never_returns_another_students_attempts(
        self, client: TestClient, admin_token: str
    ) -> None:
        first_student = _login_a_fresh_student(
            client, admin_token, email="progress.first@example.com"
        )
        second_student = _login_a_fresh_student(
            client, admin_token, email="progress.second@example.com"
        )
        _record_attempt(
            client, first_student, topic="Mars", total_questions=4, correct_count=4
        )

        response = client.get(
            "/analytics/quiz-attempts/me/progress",
            headers={"Authorization": f"Bearer {second_student}"},
        )

        assert response.status_code == 200, response.text
        assert response.json()["topics"] == []


class TestGetTopicPassRatesEndpoint:
    def test_rejects_a_missing_token_with_401(self, client: TestClient) -> None:
        response = client.get("/analytics/topic-pass-rates")

        assert response.status_code == 401

    def test_rejects_a_non_admin_caller_with_403(
        self, client: TestClient, admin_token: str
    ) -> None:
        student_token = _login_a_fresh_student(
            client, admin_token, email="topic.pass_rates.nonadmin@example.com"
        )

        response = client.get(
            "/analytics/topic-pass-rates",
            headers={"Authorization": f"Bearer {student_token}"},
        )

        assert response.status_code == 403

    def test_computes_pass_rate_across_students_for_a_topic(
        self, client: TestClient, admin_token: str
    ) -> None:
        first_student = _login_a_fresh_student(
            client, admin_token, email="topic.pass_rates.first@example.com"
        )
        second_student = _login_a_fresh_student(
            client, admin_token, email="topic.pass_rates.second@example.com"
        )
        # A distinct, unlikely-to-collide topic so this test's own
        # attempts are the only contributors to its rate.
        topic = "topic-pass-rates-test-topic"
        _record_attempt(
            client, first_student, topic=topic, total_questions=4, correct_count=4
        )
        _record_attempt(
            client, second_student, topic=topic, total_questions=4, correct_count=1
        )

        response = client.get(
            "/analytics/topic-pass-rates", headers=_admin_headers(admin_token)
        )

        assert response.status_code == 200, response.text
        rows = [row for row in response.json()["topics"] if row["topic"] == topic]
        assert len(rows) == 1
        assert rows[0]["attempted"] == 2
        assert rows[0]["passed"] == 1
        assert rows[0]["failed"] == 1
        assert rows[0]["pass_rate"] == 50.0
