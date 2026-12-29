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


def test_question_update_keeps_prior_version_for_test_scoring():
    engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def override_get_db():
        with Session() as db:
            yield db
    app.dependency_overrides[get_db] = override_get_db
    try:
        with Session() as db:
            exam = Exam(slug="revision-demo", title="Revision Demo", category="Practice")
            admin = User(email="revision-admin@example.com", full_name="Admin",
                password_hash=hash_password("secure password 12345"), role="exam_manager",
                email_verified_at=datetime.now(timezone.utc))
            student = User(email="revision-student@example.com", full_name="Student",
                password_hash=hash_password("secure password 12345"),
                email_verified_at=datetime.now(timezone.utc))
            db.add_all([exam, admin, student]); db.flush()
            question = Question(exam_id=exam.id, prompt={"en":"Original?"},
                options=[{"id":"a","en":"Correct"},{"id":"b","en":"Wrong"}],
                correct_option_ids=["a"], subject="Math", topic="Demo")
            db.add(question); db.flush()
            test = Test(exam_id=exam.id, title="Versioned Test", status="published",
                duration_minutes=20, total_marks=2)
            db.add(test); db.flush()
            item = TestQuestion(test_id=test.id, question_id=question.id, question_version=1,
                position=1, marks=2, negative_marks=1)
            db.add(item); db.commit()
            qid, examid, tid, itemid = question.id, exam.id, test.id, item.id
        client = TestClient(app)
        assert client.post("/auth/login", json={"email":"revision-admin@example.com","password":"secure password 12345"}).status_code == 200
        edited = client.put(f"/admin/questions/{qid}", json={"exam_id":examid,
            "prompt":{"en":"Edited prompt?"},"options":[{"id":"a","en":"Now wrong"},{"id":"b","en":"Now correct"}],
            "correct_option_ids":["b"],"subject":"Math","topic":"Demo"})
        assert edited.status_code == 200, edited.text
        assert edited.json()["version"] == 2
        history = client.get(f"/admin/questions/{qid}/revisions")
        assert [row["version"] for row in history.json()] == [2,1]
        client.post("/auth/logout")
        assert client.post("/auth/login", json={"email":"revision-student@example.com","password":"secure password 12345"}).status_code == 200
        started = client.post(f"/tests/{tid}/attempts")
        assert started.status_code == 201
        aid = started.json()["id"]
        assert client.put(f"/attempts/{aid}/answers/{itemid}",json={"selected_option_ids":["a"]}).status_code == 200
        result = client.post(f"/attempts/{aid}/submit")
        assert result.json()["score"] == 2
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
