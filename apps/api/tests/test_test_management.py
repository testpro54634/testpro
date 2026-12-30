from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models import Exam, Question, User
from app.security import hash_password

def test_admin_can_create_and_publish_a_test_with_versioned_question_links():
    engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def override_get_db():
        with Session() as db:
            yield db
    app.dependency_overrides[get_db] = override_get_db
    try:
        with Session() as db:
            exam = Exam(slug="railway-ntpc", title="Railway NTPC", category="Railway")
            admin = User(email="manager@example.com", full_name="Manager",
                         password_hash=hash_password("a secure password 123"),
                         role="exam_manager", email_verified_at=datetime.now(timezone.utc))
            db.add_all([exam, admin])
            db.flush()
            question = Question(exam_id=exam.id, prompt={"en": "2+2?"},
                                options=[{"id": "a", "en": "4"}, {"id": "b", "en": "5"}],
                                correct_option_ids=["a"], subject="Math", topic="Arithmetic")
            db.add(question)
            db.commit()
            exam_id, question_id = exam.id, question.id
        client = TestClient(app)
        login = client.post("/auth/login", json={"email": "manager@example.com", "password": "a secure password 123"})
        assert login.status_code == 200
        payload = {"exam_id": exam_id, "title": "NTPC Practice 01", "duration_minutes": 45,
                   "total_marks": 2, "questions": [{"question_id": question_id, "position": 1, "marks": 2}]}
        created = client.post("/admin/tests", json=payload)
        assert created.status_code == 201
        assert created.json()["status"] == "draft"
        assert created.json()["question_count"] == 1
        published = client.post(f"/admin/tests/{created.json()['id']}/publish")
        assert published.status_code == 200
        assert published.json()["status"] == "published"
        test_id = created.json()["id"]
        invalid_schedule = client.patch(f"/admin/tests/{test_id}/result-settings", json={
            "result_release_mode": "scheduled", "result_release_at": None,
            "answer_key_visible": True, "explanations_visible": True
        })
        assert invalid_schedule.status_code == 422
        from datetime import timedelta
        scheduled_at = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        scheduled = client.patch(f"/admin/tests/{test_id}/result-settings", json={
            "result_release_mode": "scheduled", "result_release_at": scheduled_at,
            "answer_key_visible": False, "explanations_visible": False
        })
        assert scheduled.status_code == 200
        assert scheduled.json()["result_release_mode"] == "scheduled"
        assert scheduled.json()["answer_key_visible"] is False
        assert scheduled.json()["explanations_visible"] is False
        assert client.post(f"/admin/tests/{test_id}/publish-results").status_code == 409
        manual = client.patch(f"/admin/tests/{test_id}/result-settings", json={
            "result_release_mode": "manual", "result_release_at": None,
            "answer_key_visible": True, "explanations_visible": False
        })
        assert manual.status_code == 200
        assert manual.json()["result_release_mode"] == "manual"
        assert client.post(f"/admin/tests/{test_id}/publish-results").json()["published"] is True
        from app.models import QuestionRevision
        with Session() as db:
            revision = db.scalar(select(QuestionRevision).where(
                QuestionRevision.question_id == question_id,
                QuestionRevision.version == 1))
            assert revision is not None
            assert revision.snapshot["prompt"] == {"en": "2+2?"}
            assert revision.snapshot["correct_option_ids"] == ["a"]
        assert client.get("/catalog/tests").json()[0]["title"] == "NTPC Practice 01"
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
