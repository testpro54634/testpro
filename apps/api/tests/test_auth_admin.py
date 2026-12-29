from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models import Exam, User
from app.security import hash_password

def setup_client():
    engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def override_get_db():
        with TestingSession() as session:
            yield session
    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), TestingSession, engine

def test_login_requires_verified_account_and_sets_http_only_session_cookie():
    client, Session, engine = setup_client()
    try:
        with Session() as db:
            user = User(email="verified@example.com", full_name="Verified Student",
                        password_hash=hash_password("long enough password 123"), email_verified_at=datetime.now(timezone.utc))
            db.add(user)
            db.commit()
        response = client.post("/auth/login", json={"email": "verified@example.com", "password": "long enough password 123"})
        assert response.status_code == 200
        assert response.json()["email"] == "verified@example.com"
        assert "bookesh_session" in response.cookies
        assert "httponly" in response.headers.get("set-cookie", "").lower()
        assert client.get("/auth/me").status_code == 200
        assert client.post("/auth/logout").status_code == 204
        assert client.get("/auth/me").status_code == 401
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()

def test_login_rejects_unverified_account():
    client, Session, engine = setup_client()
    try:
        with Session() as db:
            db.add(User(email="pending@example.com", full_name="Pending Student",
                        password_hash=hash_password("long enough password 123")))
            db.commit()
        response = client.post("/auth/login", json={"email": "pending@example.com", "password": "long enough password 123"})
        assert response.status_code == 403
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()

def test_question_bank_requires_admin_and_allows_admin_create_and_archive():
    client, Session, engine = setup_client()
    try:
        with Session() as db:
            exam = Exam(slug="ssc-cgl", title="SSC CGL", category="SSC")
            admin = User(email="admin@example.com", full_name="Exam Manager",
                         password_hash=hash_password("long enough password 123"),
                         role="exam_manager", email_verified_at=datetime.now(timezone.utc))
            db.add_all([exam, admin])
            db.commit()
            exam_id = exam.id
        assert client.get("/admin/questions").status_code == 401
        client.post("/auth/login", json={"email": "admin@example.com", "password": "long enough password 123"})
        payload = {
            "exam_id": exam_id,
            "prompt": {"en": "What is 2 + 2?", "hi": "2 + 2 कितना है?"},
            "options": [{"id": "a", "en": "3"}, {"id": "b", "en": "4"}],
            "correct_option_ids": ["b"],
            "subject": "Mathematics",
            "topic": "Arithmetic",
        }
        created = client.post("/admin/questions", json=payload)
        assert created.status_code == 201
        question_id = created.json()["id"]
        assert client.get("/admin/questions").json()[0]["id"] == question_id
        archived = client.post(f"/admin/questions/{question_id}/archive")
        assert archived.status_code == 200
        assert archived.json()["is_active"] is False
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()
