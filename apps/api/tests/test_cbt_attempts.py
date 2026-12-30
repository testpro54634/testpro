import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models import AttemptAnswer, Exam, Question, QuestionRevision, Test, TestAttempt, TestQuestion, User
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


def test_decimal_historical_scoring_manual_release_and_deadline():
    engine = create_engine("sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def override_get_db():
        with Session() as db:
            yield db
    app.dependency_overrides[get_db] = override_get_db
    try:
        with Session() as db:
            exam = Exam(slug="cbt-decimal", title="CBT Decimal", category="Practice")
            student = User(email="decimal-student@example.com", full_name="Decimal Student",
                password_hash=hash_password("secure student password 123"),
                email_verified_at=datetime.now(timezone.utc))
            db.add_all([exam, student]); db.flush()
            questions = [
                Question(exam_id=exam.id, prompt={"en":"Q1"}, options=[{"id":"a","en":"A"},{"id":"b","en":"B"}], correct_option_ids=["b"], explanation={"en":"old"}, subject="Math", topic="One"),
                Question(exam_id=exam.id, prompt={"en":"Q2"}, options=[{"id":"a","en":"A"},{"id":"b","en":"B"}], correct_option_ids=["b"], explanation={"en":"two"}, subject="Math", topic="Two"),
                Question(exam_id=exam.id, prompt={"en":"Q3"}, options=[{"id":"a","en":"A"},{"id":"b","en":"B"}], correct_option_ids=["a"], explanation={"en":"three"}, subject="Math", topic="Three"),
            ]
            db.add_all(questions); db.flush()
            snapshots = [
                {"prompt":{"en":"Q1 frozen"},"options":[{"id":"a","en":"A"},{"id":"b","en":"B"}],"correct_option_ids":["a"],"explanation":{"en":"frozen"},"subject":"Math","topic":"One","question_type":"single_choice"},
                {"prompt":{"en":"Q2"},"options":[{"id":"a","en":"A"},{"id":"b","en":"B"}],"correct_option_ids":["b"],"explanation":{"en":"two"},"subject":"Math","topic":"Two","question_type":"single_choice"},
                {"prompt":{"en":"Q3"},"options":[{"id":"a","en":"A"},{"id":"b","en":"B"}],"correct_option_ids":["a"],"explanation":{"en":"three"},"subject":"Math","topic":"Three","question_type":"single_choice"},
            ]
            db.add_all([QuestionRevision(question_id=q.id, version=1, snapshot=snapshots[i]) for i,q in enumerate(questions)])
            questions[0].correct_option_ids=["b"]
            test = Test(exam_id=exam.id, title="Decimal Test", status="published", duration_minutes=30,
                total_marks=Decimal("2.00"), negative_marking=Decimal("0.25"),
                result_release_mode="manual", answer_key_visible=False, explanations_visible=False)
            db.add(test); db.flush()
            items=[]
            for i,q in enumerate(questions):
                item=TestQuestion(test_id=test.id, question_id=q.id, question_version=1, position=i+1,
                    marks=[Decimal("1.25"),Decimal("0.50"),Decimal("0.25")][i], negative_marks=Decimal("0.25"))
                db.add(item); items.append(item)
            db.commit(); test_id=test.id; item_ids=[x.id for x in items]
        client=TestClient(app)
        assert client.post("/auth/login",json={"email":"decimal-student@example.com","password":"secure student password 123"}).status_code==200
        started=client.post(f"/tests/{test_id}/attempts"); assert started.status_code==201
        attempt_id=started.json()["id"]
        assert client.put(f"/attempts/{attempt_id}/answers/{item_ids[0]}",json={"selected_option_ids":["a"]}).status_code==200
        assert client.put(f"/attempts/{attempt_id}/answers/{item_ids[1]}",json={"selected_option_ids":["a"]}).status_code==200
        with Session() as db:
            attempt=db.get(TestAttempt,attempt_id); attempt.deadline_at=datetime.now(timezone.utc)-timedelta(seconds=2); db.commit()
        submitted=client.post(f"/attempts/{attempt_id}/submit")
        assert submitted.status_code==200 and submitted.json()["status"]=="expired"
        assert submitted.json()["score"] is None and submitted.json()["correct_count"] is None
        assert client.post(f"/attempts/{attempt_id}/submit").json()["status"]=="expired"
        assert client.get(f"/attempts/{attempt_id}/review").status_code==403
        with Session() as db:
            attempt=db.get(TestAttempt,attempt_id)
            assert attempt.score==Decimal("1.00")
            assert (attempt.correct_count,attempt.incorrect_count,attempt.unanswered_count)==(1,1,1)
            db.get(Test,test_id).results_published=True; db.commit()
        review=client.get(f"/attempts/{attempt_id}/review")
        assert review.status_code==200 and review.json()["score"]==1
        assert "correct_option_ids" not in review.json()["questions"][0]
        assert "explanation" not in review.json()["questions"][0]
        assert client.put(f"/attempts/{attempt_id}/answers/{item_ids[0]}",json={"selected_option_ids":["b"]}).status_code==409
    finally:
        app.dependency_overrides.pop(get_db,None); engine.dispose()




def test_postgres_concurrent_attempt_start_answer_save_and_submit():
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("PostgreSQL concurrency test requires TEST_DATABASE_URL")
    engine = create_engine(database_url, pool_size=10, max_overflow=10)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    def override_get_db():
        with Session() as db:
            yield db
    app.dependency_overrides[get_db] = override_get_db
    clients = []
    try:
        with Session() as db:
            exam = Exam(slug="parallel-cbt", title="Parallel CBT", category="Practice")
            student = User(email="parallel-student@example.com", full_name="Parallel Student",
                password_hash=hash_password("secure student password 123"),
                email_verified_at=datetime.now(timezone.utc))
            db.add_all([exam, student]); db.flush()
            question = Question(exam_id=exam.id, prompt={"en":"Concurrent question"},
                options=[{"id":"a","en":"A"},{"id":"b","en":"B"}], correct_option_ids=["a"],
                subject="Math", topic="Concurrency")
            db.add(question); db.flush()
            test = Test(exam_id=exam.id, title="Parallel Test", status="published",
                duration_minutes=20, total_marks=1, negative_marking=0, attempt_limit=1)
            db.add(test); db.flush()
            item = TestQuestion(test_id=test.id, question_id=question.id, question_version=1,
                position=1, marks=1, negative_marks=0)
            db.add(item); db.commit()
            test_id, item_id = test.id, item.id
        first, second = TestClient(app), TestClient(app)
        clients.extend([first, second])
        for client in clients:
            assert client.post("/auth/login", json={"email":"parallel-student@example.com",
                "password":"secure student password 123"}).status_code == 200
        with ThreadPoolExecutor(max_workers=2) as pool:
            starts = list(pool.map(lambda client: client.post(f"/tests/{test_id}/attempts"), clients))
        assert [response.status_code for response in starts] == [201, 201]
        attempt_ids = {response.json()["id"] for response in starts}
        assert len(attempt_ids) == 1
        attempt_id = next(iter(attempt_ids))
        with ThreadPoolExecutor(max_workers=2) as pool:
            saves = list(pool.map(lambda pair: pair[0].put(
                f"/attempts/{attempt_id}/answers/{item_id}",
                json={"selected_option_ids":[pair[1]]}), [(first,"a"),(second,"b")]))
        assert [response.status_code for response in saves] == [200, 200]
        with ThreadPoolExecutor(max_workers=2) as pool:
            submissions = list(pool.map(lambda client: client.post(
                f"/attempts/{attempt_id}/submit"), clients))
        assert [response.status_code for response in submissions] == [200, 200]
        assert submissions[0].json()["status"] == submissions[1].json()["status"]
        assert submissions[0].json()["score"] == submissions[1].json()["score"]
        assert submissions[0].json()["correct_count"] == submissions[1].json()["correct_count"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            limited = list(pool.map(lambda client: client.post(f"/tests/{test_id}/attempts"), clients))
        assert [response.status_code for response in limited] == [409, 409]
        with Session() as db:
            attempts = db.query(TestAttempt).filter_by(test_id=test_id).all()
            assert len(attempts) == 1
            assert attempts[0].status == "submitted"
            assert attempts[0].submitted_at is not None
            assert attempts[0].score == Decimal(str(submissions[0].json()["score"]))
            assert db.query(AttemptAnswer).filter_by(attempt_id=attempt_id).count() == 1
    finally:
        app.dependency_overrides.pop(get_db, None)
        for client in clients:
            client.close()
        Base.metadata.drop_all(engine)
        engine.dispose()
