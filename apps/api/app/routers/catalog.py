from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.models import Exam, Test
from app.schemas import ExamSummary, PublishedTestSummary

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/exams", response_model=list[ExamSummary])
def list_exams(db: Session = Depends(get_db)):
    statement = select(Exam).where(Exam.is_active.is_(True)).order_by(Exam.category, Exam.title)
    return db.scalars(statement).all()


@router.get("/tests", response_model=list[PublishedTestSummary])
def list_published_tests(db: Session = Depends(get_db)):
    statement = (
        select(Test, Exam.title, Exam.category)
        .join(Exam, Test.exam_id == Exam.id)
        .where(Test.status == "published", Exam.is_active.is_(True))
        .order_by(Test.created_at.desc(), Test.title)
    )
    rows = db.execute(statement).all()
    return [
        PublishedTestSummary(
            id=test.id,
            title=test.title,
            description=test.description,
            duration_minutes=test.duration_minutes,
            total_marks=test.total_marks,
            is_paid=test.is_paid,
            price_paise=test.price_paise,
            exam_title=exam_title,
            exam_category=exam_category,
        )
        for test, exam_title, exam_category in rows
    ]
