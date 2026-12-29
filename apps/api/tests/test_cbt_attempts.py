from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models import Exam, Question, Test, TestQuestion, User
from app.security import hash_password


def test_student_attempt_saves_answers_and_scores_on_submit():
    engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def override_get_db():
        with Session() as db:
            yield db
    app.dependency_overrides[get_db] = override_get_db
    try:
        with Session() as db:
            exam = Exam(slug="cbt-demo", title="CBT Demo", category="Practice")
            student = User(email="cbt-student@example.com", full_name="CBT Student",
                password_hash=hash_password("secure student password 123"),
                email_verified_at=datetime.now(timezone.utc))
            db.add_all([exam, student])
            db.flush()
            question = Question(exam_id=exam.id, prompt={"en": "2 + 2?"},
                options=[{"id": "a", "en": "4"}, {"id": "b", "en": "5"}],
                correct_option_ids=["a"], subject="Math", topic="Arithmetic")
            db.add(question)
            db.flush()
            test = Test(exam_id=exam.id, title="CBT Sample", status="published",
                duration_minutes=30, total_marks=2, negative_marking=1)
            db.add(test)
            db.flush()
            item = TestQuestion(test_id=test.id, question_id=question.id,
                question_version=1, position=1, marks=2, negative_marks=1)
            db.add(item)
            db.commit()
            test_id, item_id = test.id, item.id
        client = TestClient(app)
        assert client.post("/auth/login", json={"email": "cbt-student@example.com",
            "password": "secure student password 123"}).status_code == 200
        started = client.post(f"/tests/{test_id}/attempts")
        assert started.status_code == 201
        attempt_id = started.json()["id"]
        assert "correct_option_ids" not in str(started.json())
        saved = client.put(f"/attempts/{attempt_id}/answers/{item_id}",
            json={"selected_option_ids": ["a"]})
        assert saved.status_code == 200
        submitted = client.post(f"/attempts/{attempt_id}/submit")
        assert submitted.status_code == 200
        assert submitted.json()["score"] == 2
        assert submitted.json()["correct_count"] == 1
        assert submitted.json()["unanswered_count"] == 0
        assert client.put(f"/attempts/{attempt_id}/answers/{item_id}",
            json={"selected_option_ids": ["b"]}).status_code == 409
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
