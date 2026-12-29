from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.models import AuditLog, OneTimeToken, User


def test_user_audit_and_one_time_token_schema_can_be_created():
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
        token = session.query(OneTimeToken).one()
        assert token.purpose == "email_verification"
        assert token.consumed_at is None
    engine.dispose()
