from datetime import datetime, timezone
from types import SimpleNamespace
from urllib.parse import urlparse, parse_qs
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models import User, OneTimeToken
from app.security import hash_password

def client_db():
    engine=create_engine("sqlite+pysqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    def override():
        with Session() as db: yield db
    app.dependency_overrides[get_db]=override
    return TestClient(app),Session,engine

def test_registration_verification_and_login(monkeypatch):
    from app.routers import auth
    client,Session,engine=client_db()
    sent={}
    monkeypatch.setattr(auth,"get_settings",lambda:SimpleNamespace(smtp_host="mail.example",smtp_from="noreply@example.com",web_origin="https://exam.example"))
    monkeypatch.setattr(auth,"send_account_email",lambda to,subject,body:sent.update({"to":to,"body":body}))
    try:
        response=client.post("/auth/register",json={"email":"new@example.com","full_name":"New Student","password":"a long secure password 123"})
        assert response.status_code==201
        assert sent["to"]=="new@example.com"
        token=parse_qs(urlparse(sent["body"].split(" ")[-1]).query)["token"][0]
        verified=client.post("/auth/verify-email",json={"token":token})
        assert verified.status_code==200
        assert client.post("/auth/verify-email",json={"token":token}).status_code==400
        login=client.post("/auth/login",json={"email":"new@example.com","password":"a long secure password 123"})
        assert login.status_code==200
    finally:
        app.dependency_overrides.pop(get_db,None)
        engine.dispose()

def test_password_reset_consumes_token_and_revokes_sessions(monkeypatch):
    from app.routers import auth
    client,Session,engine=client_db()
    sent={}
    monkeypatch.setattr(auth,"get_settings",lambda:SimpleNamespace(smtp_host="mail.example",smtp_from="noreply@example.com",web_origin="https://exam.example"))
    monkeypatch.setattr(auth,"send_account_email",lambda to,subject,body:sent.update({"body":body}))
    try:
        with Session() as db:
            user=User(email="reset@example.com",full_name="Reset Student",password_hash=hash_password("old secure password 123"),email_verified_at=datetime.now(timezone.utc))
            db.add(user);db.commit()
        client.post("/auth/login",json={"email":"reset@example.com","password":"old secure password 123"})
        response=client.post("/auth/forgot-password",json={"email":"reset@example.com"})
        assert response.status_code==200
        token=parse_qs(urlparse(sent["body"].split(" ")[-1]).query)["token"][0]
        changed=client.post("/auth/reset-password",json={"token":token,"password":"new secure password 456"})
        assert changed.status_code==200
        assert client.post("/auth/reset-password",json={"token":token,"password":"another secure password 789"}).status_code==400
        assert client.get("/auth/me").status_code==401
        assert client.post("/auth/login",json={"email":"reset@example.com","password":"new secure password 456"}).status_code==200
    finally:
        app.dependency_overrides.pop(get_db,None)
        engine.dispose()
