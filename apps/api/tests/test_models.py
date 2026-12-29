from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.database import Base
from app.models import AuditLog, User

def test_user_and_audit_log_schema_can_be_created():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        user = User(email="student@example.com", password_hash="argon2-hash", full_name="Test Student")
        session.add(user)
        session.flush()
        session.add(AuditLog(actor_user_id=user.id, action="user.created", resource_type="user", resource_id=user.id))
        session.commit()
        assert session.query(User).count() == 1
        assert session.query(AuditLog).count() == 1
    engine.dispose()
