from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.dependencies import get_db, require_admin
from app.models import User, TestAttempt, Test
router = APIRouter(prefix="/admin", tags=["admin-operations"])

@router.get("/students")
def list_students(q: str | None = None, active: bool | None = None,
                  limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0),
                  db: Session = Depends(get_db), _: User = Depends(require_admin)):
    statement = select(User).where(User.role == "student").order_by(User.created_at.desc())
    if q:
        term = "%" + q.strip().replace("%", "\\%").replace("_", "\\_") + "%"
        statement = statement.where((User.full_name.ilike(term)) | (User.email.ilike(term)))
    if active is not None:
        statement = statement.where(User.is_active.is_(active))
    return [{"id": u.id, "full_name": u.full_name, "email": u.email,
             "email_verified": u.email_verified_at is not None, "is_active": u.is_active,
             "created_at": u.created_at.isoformat()} for u in db.scalars(statement.limit(limit).offset(offset)).all()]

@router.get("/reports/overview")
def reports_overview(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    students = db.scalar(select(func.count()).select_from(User).where(User.role == "student")) or 0
    tests = db.scalar(select(func.count()).select_from(Test)) or 0
    published = db.scalar(select(func.count()).select_from(Test).where(Test.status == "published")) or 0
    attempts = db.scalar(select(func.count()).select_from(TestAttempt)) or 0
    submitted = db.scalar(select(func.count()).select_from(TestAttempt).where(TestAttempt.status.in_({"submitted", "expired"}))) or 0
    average = db.scalar(select(func.avg(TestAttempt.score)).where(TestAttempt.status.in_({"submitted", "expired"})))
    return {"students_total": students, "tests_total": tests, "tests_published": published,
            "attempts_total": attempts, "attempts_completed": submitted,
            "average_score": round(float(average), 2) if average is not None else None}
