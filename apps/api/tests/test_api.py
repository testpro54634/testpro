from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models import Exam, Test


def test_liveness_is_available():
    response = TestClient(app).get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_database_failure(monkeypatch):
    from app import main

    class BrokenConnection:
        def __enter__(self):
            raise OperationalError("SELECT 1", {}, Exception("database unavailable"))

        def __exit__(self, *args):
            return False

    class BrokenEngine:
        def connect(self):
            return BrokenConnection()

    monkeypatch.setattr(main, "engine", BrokenEngine())
    response = TestClient(app).get("/health/ready")
    assert response.status_code == 503


def test_catalog_returns_active_exams_and_published_tests_only():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        with TestingSession() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestingSession() as session:
            exam = Exam(slug="ssc-cgl", title="SSC CGL", category="SSC")
            hidden_exam = Exam(slug="hidden-exam", title="Hidden Exam", category="Other", is_active=False)
            session.add_all([exam, hidden_exam])
            session.flush()
            session.add_all([
                Test(exam_id=exam.id, title="Published Mock", status="published", duration_minutes=60, total_marks=100),
                Test(exam_id=exam.id, title="Draft Mock", status="draft", duration_minutes=30, total_marks=50),
                Test(exam_id=hidden_exam.id, title="Hidden Published Mock", status="published", duration_minutes=30, total_marks=50),
            ])
            session.commit()

        client = TestClient(app)
        exams = client.get("/catalog/exams")
        tests = client.get("/catalog/tests")
        assert exams.status_code == 200
        assert [item["slug"] for item in exams.json()] == ["ssc-cgl"]
        assert tests.status_code == 200
        assert [item["title"] for item in tests.json()] == ["Published Mock"]
        assert tests.json()[0]["exam_category"] == "SSC"
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


from pydantic import ValidationError
import pytest

from app.schemas import QuestionCreateInput


def valid_question_payload():
    return {
        "exam_id": "00000000-0000-0000-0000-000000000001",
        "prompt": {"en": "What is 2 + 2?", "hi": "2 + 2 कितना है?"},
        "options": [
            {"id": "a", "en": "3", "hi": "३"},
            {"id": "b", "en": "4", "hi": "४"},
        ],
        "correct_option_ids": ["b"],
        "subject": "Mathematics",
        "topic": "Arithmetic",
    }


def test_question_input_accepts_valid_bilingual_single_choice():
    question = QuestionCreateInput.model_validate(valid_question_payload())
    assert question.question_type == "single_choice"
    assert question.correct_option_ids == ["b"]


@pytest.mark.parametrize("correct_ids", [["a", "b"], ["missing"], []])
def test_question_input_rejects_invalid_single_choice_answers(correct_ids):
    payload = valid_question_payload()
    payload["correct_option_ids"] = correct_ids
    with pytest.raises(ValidationError):
        QuestionCreateInput.model_validate(payload)


def test_question_input_rejects_duplicate_option_ids():
    payload = valid_question_payload()
    payload["options"][1]["id"] = "a"
    with pytest.raises(ValidationError):
        QuestionCreateInput.model_validate(payload)


def test_question_input_accepts_multiple_choice_with_multiple_answers():
    payload = valid_question_payload()
    payload["question_type"] = "multiple_choice"
    payload["correct_option_ids"] = ["a", "b"]
    question = QuestionCreateInput.model_validate(payload)
    assert len(question.correct_option_ids) == 2
