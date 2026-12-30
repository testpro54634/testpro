from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.dependencies import get_db, require_admin
from app.models import AuditLog, Exam, Question, QuestionRevision, Test, TestQuestion, User
from app.schemas import ResultReleaseInput, TestCreateInput

router = APIRouter(prefix="/admin/tests", tags=["admin-test-management"])

def serialize_test(test: Test) -> dict:
    return {"id": test.id, "exam_id": test.exam_id, "title": test.title,
            "description": test.description, "status": test.status,
            "duration_minutes": test.duration_minutes, "total_marks": test.total_marks,
            "negative_marking": test.negative_marking, "is_paid": test.is_paid,
            "price_paise": test.price_paise, "attempt_limit": test.attempt_limit,
            "question_count": len(test.items), "available_from": test.available_from,
            "available_until": test.available_until,
            "result_release_mode": test.result_release_mode, "result_release_at": test.result_release_at,
            "results_published": test.results_published, "answer_key_visible": test.answer_key_visible,
            "explanations_visible": test.explanations_visible}

@router.get("")
def list_tests(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    return [serialize_test(test) for test in db.scalars(select(Test).order_by(Test.created_at.desc())).all()]

@router.post("", status_code=status.HTTP_201_CREATED)
def create_test(payload: TestCreateInput, db: Session = Depends(get_db),
                actor: User = Depends(require_admin)):
    exam = db.get(Exam, payload.exam_id)
    if not exam or not exam.is_active:
        raise HTTPException(status_code=404, detail="Active exam not found")
    ids = [item.question_id for item in payload.questions]
    found = db.scalars(select(Question).where(Question.id.in_(ids), Question.exam_id == exam.id,
                                               Question.is_active.is_(True))).all()
    by_id = {question.id: question for question in found}
    if len(by_id) != len(ids):
        raise HTTPException(status_code=422, detail="Every test question must be active and belong to the selected exam")
    test_data = payload.model_dump(exclude={"questions"})
    test = Test(**test_data, status="draft")
    db.add(test)
    db.flush()
    for item in payload.questions:
        question = by_id[item.question_id]
        db.add(TestQuestion(test_id=test.id, question_id=question.id,
                            question_version=question.version, position=item.position,
                            marks=item.marks, negative_marks=item.negative_marks))
    db.add(AuditLog(actor_user_id=actor.id, action="test.created", resource_type="test",
                    resource_id=test.id))
    db.commit()
    db.refresh(test)
    return serialize_test(test)

@router.post("/{test_id}/publish")
def publish_test(test_id: str, db: Session = Depends(get_db),
                 actor: User = Depends(require_admin)):
    test = db.get(Test, test_id)
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    if test.status == "published":
        return serialize_test(test)
    if not test.items:
        raise HTTPException(status_code=409, detail="A test must contain questions before publishing")
    if test.is_paid and test.price_paise <= 0:
        raise HTTPException(status_code=409, detail="Paid test price is not configured")
    # Freeze the exact question content and answer key used by this published test.
    # Later edits to the question bank must never change an active or historical test.
    for item in test.items:
        question = db.get(Question, item.question_id)
        if question is None or not question.is_active:
            raise HTTPException(status_code=409, detail="A test question is no longer active")
        revision = db.scalar(select(QuestionRevision).where(
            QuestionRevision.question_id == question.id,
            QuestionRevision.version == item.question_version))
        if revision is None:
            if question.version != item.question_version:
                raise HTTPException(status_code=409, detail="A test question revision is missing")
            db.add(QuestionRevision(
                question_id=question.id,
                version=question.version,
                snapshot={
                    "question_type": question.question_type,
                    "language": question.language,
                    "prompt": question.prompt,
                    "options": question.options,
                    "correct_option_ids": question.correct_option_ids,
                    "explanation": question.explanation,
                    "subject": question.subject,
                    "topic": question.topic,
                    "difficulty": question.difficulty,
                },
            ))
    db.flush()
    test.status = "published"
    db.add(AuditLog(actor_user_id=actor.id, action="test.published", resource_type="test",
                    resource_id=test.id))
    db.commit()
    db.refresh(test)
    return serialize_test(test)


@router.patch("/{test_id}/result-settings")
def update_result_settings(test_id: str, payload: ResultReleaseInput,
                           db: Session = Depends(get_db), actor: User = Depends(require_admin)):
    test = db.scalar(select(Test).where(Test.id == test_id).with_for_update())
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    test.result_release_mode = payload.result_release_mode
    test.result_release_at = payload.result_release_at
    test.answer_key_visible = payload.answer_key_visible
    test.explanations_visible = payload.explanations_visible
    if payload.result_release_mode != "manual":
        test.results_published = False
    db.add(AuditLog(actor_user_id=actor.id, action="test.result_settings_updated",
                    resource_type="test", resource_id=test.id))
    db.commit()
    db.refresh(test)
    return serialize_test(test)


@router.post("/{test_id}/publish-results")
def publish_results(test_id: str, db: Session = Depends(get_db),
                    actor: User = Depends(require_admin)):
    test = db.scalar(select(Test).where(Test.id == test_id).with_for_update())
    if not test:
        raise HTTPException(status_code=404, detail="Test not found")
    if test.result_release_mode != "manual":
        raise HTTPException(status_code=409, detail="Manual publication is only available in manual release mode")
    test.results_published = True
    db.add(AuditLog(actor_user_id=actor.id, action="test.results_published",
                    resource_type="test", resource_id=test.id))
    db.commit()
    return {"published": True, "test_id": test.id}
