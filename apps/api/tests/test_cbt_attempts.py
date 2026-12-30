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


