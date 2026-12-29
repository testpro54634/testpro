from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import Base
from app.models import AuditLog, Exam, OneTimeToken, Question, Test, TestQuestion, User


def test_identity_and_token_schema_can_be_created():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        user = User(email="student@example.com", password_hash="argon2-hash", full_name="Test Student")
        session.add(user)
        session.flush()
        session.add(AuditLog(actor_user_id=user.id, action="user.created", resource_type="user", resource_id=user.id))
        session.add(OneTimeToken(
            user_id=user.id,
            token_hash="a" * 64,
            purpose="email_verification",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        ))
        session.commit()
        assert session.query(User).count() == 1
        assert session.query(AuditLog).count() == 1
        assert session.query(OneTimeToken).one().consumed_at is None
    engine.dispose()


def test_exam_question_and_test_definitions_preserve_question_version():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        exam = Exam(slug="ssc-cgl", title="SSC CGL", category="SSC")
        session.add(exam)
        session.flush()
        question = Question(
            exam_id=exam.id,
            question_type="single_choice",
            language="bilingual",
            prompt={"en": "What is 2 + 2?", "hi": "2 + 2 कितना है?"},
            options=[
                {"id": "a", "en": "3", "hi": "३"},
                {"id": "b", "en": "4", "hi": "४"},
            ],
            correct_option_ids=["b"],
            explanation={"en": "Two plus two is four.", "hi": "दो और दो चार होते हैं।"},
            subject="Mathematics",
            topic="Arithmetic",
            difficulty="easy",
            version=3,
        )
        session.add(question)
        session.flush()
        test = Test(
            exam_id=exam.id,
            title="SSC CGL Mock 01",
            status="draft",
            duration_minutes=60,
            total_marks=100,
        )
        session.add(test)
        session.flush()
        session.add(TestQuestion(
            test_id=test.id,
            question_id=question.id,
            question_version=question.version,
            position=1,
            marks=2,
            negative_marks=1,
        ))
        session.commit()
        item = session.query(TestQuestion).one()
        assert item.question_version == 3
        assert item.question_id == question.id
        assert item.position == 1
    engine.dispose()


def test_test_duration_constraint_rejects_zero():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        exam = Exam(slug="railway-rrb", title="RRB NTPC", category="Railway")
        session.add(exam)
        session.flush()
        session.add(Test(
            exam_id=exam.id,
            title="Invalid duration",
            status="draft",
            duration_minutes=0,
            total_marks=10,
        ))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            raise AssertionError("A zero-minute test must be rejected")
    engine.dispose()
