from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.dependencies import get_db, require_admin
from app.models import AuditLog, Exam, Question, User
from app.schemas import QuestionCreateInput

router = APIRouter(prefix="/admin/questions", tags=["admin-question-bank"])

def serialize_question(question: Question) -> dict:
    return {"id": question.id, "exam_id": question.exam_id, "question_type": question.question_type,
            "language": question.language, "prompt": question.prompt, "options": question.options,
            "correct_option_ids": question.correct_option_ids, "explanation": question.explanation,
            "subject": question.subject, "topic": question.topic, "difficulty": question.difficulty,
            "version": question.version, "is_active": question.is_active,
            "created_at": question.created_at, "updated_at": question.updated_at}

@router.get("")
def list_questions(exam_id: str | None = None, subject: str | None = None,
                   active: bool | None = True, limit: int = Query(default=50, ge=1, le=100),
                   offset: int = Query(default=0, ge=0), db: Session = Depends(get_db),
                   _: User = Depends(require_admin)):
    statement = select(Question).order_by(Question.created_at.desc())
    if exam_id:
        statement = statement.where(Question.exam_id == exam_id)
    if subject:
        statement = statement.where(Question.subject == subject)
    if active is not None:
        statement = statement.where(Question.is_active.is_(active))
    return [serialize_question(row) for row in db.scalars(statement.limit(limit).offset(offset)).all()]

@router.post("", status_code=status.HTTP_201_CREATED)
def create_question(payload: QuestionCreateInput, db: Session = Depends(get_db),
                    actor: User = Depends(require_admin)):
    exam = db.get(Exam, payload.exam_id)
    if not exam or not exam.is_active:
        raise HTTPException(status_code=404, detail="Active exam not found")
    question = Question(**payload.model_dump())
    db.add(question)
    db.flush()
    db.add(AuditLog(actor_user_id=actor.id, action="question.created", resource_type="question",
                    resource_id=question.id, details=f"version={question.version}"))
    db.commit()
    db.refresh(question)
    return serialize_question(question)

@router.post("/{question_id}/archive")
def archive_question(question_id: str, db: Session = Depends(get_db),
                     actor: User = Depends(require_admin)):
    question = db.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    if question.is_active:
        question.is_active = False
        question.updated_at = datetime.now(timezone.utc)
        db.add(AuditLog(actor_user_id=actor.id, action="question.archived", resource_type="question",
                        resource_id=question.id))
        db.commit()
    return {"id": question.id, "is_active": question.is_active}
