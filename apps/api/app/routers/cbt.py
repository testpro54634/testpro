from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.dependencies import get_current_user, get_db
from app.models import AttemptAnswer, Question, QuestionRevision, Test, TestAttempt, TestQuestion, User

router = APIRouter(tags=["cbt-attempts"])


class AnswerInput(BaseModel):
    selected_option_ids: list[str] = Field(max_length=8)
    is_marked_for_review: bool = False


def as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def result_is_released(test: Test, now: datetime | None = None) -> bool:
    now = now or datetime.now(timezone.utc)
    if test.result_release_mode == "immediate":
        return True
    if test.result_release_mode == "manual":
        return bool(test.results_published)
    return bool(test.result_release_at and as_utc(test.result_release_at) <= now)


def score_attempt(db: Session, attempt: TestAttempt, test: Test, expired: bool = False) -> None:
    items = db.scalars(select(TestQuestion).where(TestQuestion.test_id == test.id)).all()
    answers = {a.test_question_id: a for a in db.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)).all()}
    correct = incorrect = unanswered = 0
    total = Decimal("0.00")
    for item in items:
        answer = answers.get(item.id)
        selected = set(answer.selected_option_ids if answer else [])
        if not selected:
            unanswered += 1
        else:
            revision = db.scalar(select(QuestionRevision).where(
                QuestionRevision.question_id == item.question_id,
                QuestionRevision.version == item.question_version))
            question = db.get(Question, item.question_id) if revision is None else None
            correct_ids = revision.snapshot["correct_option_ids"] if revision else (question.correct_option_ids if question else [])
            if selected == set(correct_ids):
                correct += 1
                total += Decimal(item.marks)
            else:
                incorrect += 1
                total -= Decimal(item.negative_marks)
    attempt.score = total
    attempt.correct_count = correct
    attempt.incorrect_count = incorrect
    attempt.unanswered_count = unanswered
    attempt.status = "expired" if expired else "submitted"
    attempt.submitted_at = datetime.now(timezone.utc)


def serialize_attempt(db: Session, attempt: TestAttempt, include_questions: bool = True) -> dict:
    now = datetime.now(timezone.utc)
    remaining = max(0, int((as_utc(attempt.deadline_at) - now).total_seconds()))
    test = db.get(Test, attempt.test_id)
    released = result_is_released(test, now)
    result = {"id": attempt.id, "test_id": attempt.test_id, "status": attempt.status,
              "started_at": attempt.started_at, "deadline_at": attempt.deadline_at,
              "remaining_seconds": remaining, "results_released": released,
              "score": attempt.score if released else None,
              "correct_count": attempt.correct_count if released else None,
              "incorrect_count": attempt.incorrect_count if released else None,
              "unanswered_count": attempt.unanswered_count if released else None}
    if include_questions and attempt.status == "in_progress":
        rows = db.execute(select(TestQuestion, Question).join(
            Question, Question.id == TestQuestion.question_id
        ).where(TestQuestion.test_id == attempt.test_id).order_by(TestQuestion.position)).all()
        saved_rows = db.scalars(select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)).all()
        saved = {a.test_question_id: a for a in saved_rows}
        question_payloads = []
        for item, question in rows:
            revision = db.scalar(select(QuestionRevision).where(
                QuestionRevision.question_id == item.question_id,
                QuestionRevision.version == item.question_version))
            snapshot = revision.snapshot if revision else {
                "question_type": question.question_type, "language": question.language,
                "prompt": question.prompt, "options": question.options,
                "subject": question.subject, "topic": question.topic,
            }
            question_payloads.append({"test_question_id": item.id, "position": item.position,
                "marks": item.marks, "negative_marks": item.negative_marks,
                "question": {"id": question.id, "type": snapshot.get("question_type", question.question_type),
                             "language": snapshot.get("language", question.language),
                             "prompt": snapshot["prompt"], "options": snapshot["options"],
                             "subject": snapshot.get("subject", question.subject),
                             "topic": snapshot.get("topic", question.topic)},
                "selected_option_ids": saved[item.id].selected_option_ids if item.id in saved else [],
                "is_marked_for_review": saved[item.id].is_marked_for_review if item.id in saved else False})
        result["questions"] = question_payloads
    return result


@router.post("/tests/{test_id}/attempts", status_code=201)
def start_attempt(test_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    # Serialize attempt creation per test on databases that support row locks.
    test = db.scalar(select(Test).where(Test.id == test_id).with_for_update())
    if test is not None:
        db.refresh(test, attribute_names=["items"])
    if not test or test.status != "published":
        raise HTTPException(status_code=404, detail="Published test not found")
    if test.is_paid:
        raise HTTPException(status_code=402, detail="A verified purchase is required for this paid test")
    now = datetime.now(timezone.utc)
    if test.available_from and as_utc(test.available_from) > now:
        raise HTTPException(status_code=409, detail="Test is not available yet")
    if test.available_until and as_utc(test.available_until) <= now:
        raise HTTPException(status_code=409, detail="Test availability has ended")
    existing = db.scalar(select(TestAttempt).where(
        TestAttempt.user_id == user.id, TestAttempt.test_id == test.id,
        TestAttempt.status == "in_progress").order_by(
            TestAttempt.started_at.desc()).with_for_update())
    if existing:
        if as_utc(existing.deadline_at) <= now:
            score_attempt(db, existing, test, expired=True)
            db.commit()
        else:
            return serialize_attempt(db, existing)
    count = db.scalar(select(func.count()).select_from(TestAttempt).where(
        TestAttempt.user_id == user.id, TestAttempt.test_id == test.id)) or 0
    if test.attempt_limit is not None and count >= test.attempt_limit:
        raise HTTPException(status_code=409, detail="Attempt limit reached")
    if not test.items:
        raise HTTPException(status_code=409, detail="Test has no questions")
    attempt = TestAttempt(user_id=user.id, test_id=test.id,
                          deadline_at=now + timedelta(minutes=test.duration_minutes))
    db.add(attempt)
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        from sqlalchemy.exc import IntegrityError
        if isinstance(exc, IntegrityError):
            concurrent = db.scalar(select(TestAttempt).where(
                TestAttempt.user_id == user.id, TestAttempt.test_id == test.id,
                TestAttempt.status == "in_progress").order_by(TestAttempt.started_at.desc()))
            if concurrent and as_utc(concurrent.deadline_at) > datetime.now(timezone.utc):
                return serialize_attempt(db, concurrent)
            raise HTTPException(status_code=409, detail="Attempt could not be started safely") from exc
        raise
    db.refresh(attempt)
    return serialize_attempt(db, attempt)


@router.put("/attempts/{attempt_id}/answers/{test_question_id}")
def save_answer(attempt_id: str, test_question_id: str, payload: AnswerInput,
                db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    attempt = db.scalar(select(TestAttempt).where(TestAttempt.id == attempt_id,
        TestAttempt.user_id == user.id).with_for_update())
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    test = db.get(Test, attempt.test_id)
    if attempt.status != "in_progress":
        raise HTTPException(status_code=409, detail="Attempt is already closed")
    if as_utc(attempt.deadline_at) <= datetime.now(timezone.utc):
        score_attempt(db, attempt, test, expired=True)
        db.commit()
        raise HTTPException(status_code=409, detail="Time is over; attempt was submitted")
    item = db.scalar(select(TestQuestion).where(
        TestQuestion.id == test_question_id, TestQuestion.test_id == test.id))
    if not item:
        raise HTTPException(status_code=404, detail="Question is not part of this test")
    question = db.get(Question, item.question_id)
    revision = db.scalar(select(QuestionRevision).where(QuestionRevision.question_id == item.question_id, QuestionRevision.version == item.question_version))
    snapshot = revision.snapshot if revision else {"options": question.options, "question_type": question.question_type}
    allowed = {option["id"] for option in snapshot["options"]}
    if len(set(payload.selected_option_ids)) != len(payload.selected_option_ids) or not set(payload.selected_option_ids).issubset(allowed):
        raise HTTPException(status_code=422, detail="Selected options are invalid")
    if snapshot.get("question_type", question.question_type) == "single_choice" and len(payload.selected_option_ids) > 1:
        raise HTTPException(status_code=422, detail="Only one option can be selected")
    answer = db.scalar(select(AttemptAnswer).where(
        AttemptAnswer.attempt_id == attempt.id, AttemptAnswer.test_question_id == item.id))
    if answer:
        answer.selected_option_ids = payload.selected_option_ids
        answer.is_marked_for_review = payload.is_marked_for_review
    else:
        db.add(AttemptAnswer(attempt_id=attempt.id, test_question_id=item.id,
                             selected_option_ids=payload.selected_option_ids,
                             is_marked_for_review=payload.is_marked_for_review))
    db.commit()
    return {"saved": True, "test_question_id": item.id, "selected_option_ids": payload.selected_option_ids,
            "is_marked_for_review": payload.is_marked_for_review}


@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    attempt = db.scalar(select(TestAttempt).where(TestAttempt.id == attempt_id,
        TestAttempt.user_id == user.id).with_for_update())
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status == "in_progress":
        test = db.get(Test, attempt.test_id)
        expired = as_utc(attempt.deadline_at) <= datetime.now(timezone.utc)
        score_attempt(db, attempt, test, expired=expired)
        db.commit()
        db.refresh(attempt)
    return serialize_attempt(db, attempt, include_questions=False)


@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    attempt = db.scalar(select(TestAttempt).where(TestAttempt.id == attempt_id,
        TestAttempt.user_id == user.id))
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status == "in_progress" and as_utc(attempt.deadline_at) <= datetime.now(timezone.utc):
        test = db.get(Test, attempt.test_id)
        score_attempt(db, attempt, test, expired=True)
        db.commit()
        db.refresh(attempt)
    return serialize_attempt(db, attempt)

@router.get("/my/attempts")
def my_attempts(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.execute(select(TestAttempt, Test).join(Test, Test.id == TestAttempt.test_id)
                      .where(TestAttempt.user_id == user.id)
                      .order_by(TestAttempt.started_at.desc()).limit(100)).all()
    now = datetime.now(timezone.utc)
    changed = False
    for attempt, test in rows:
        if attempt.status == "in_progress" and as_utc(attempt.deadline_at) <= now:
            score_attempt(db, attempt, test, expired=True)
            changed = True
    if changed:
        db.commit()
    return [{"id": attempt.id, "test_id": test.id, "test_title": test.title,
             "status": attempt.status, "started_at": attempt.started_at,
             "submitted_at": attempt.submitted_at, "results_released": result_is_released(test),
             "score": attempt.score if result_is_released(test) else None,
             "correct_count": attempt.correct_count if result_is_released(test) else None,
             "incorrect_count": attempt.incorrect_count if result_is_released(test) else None,
             "unanswered_count": attempt.unanswered_count if result_is_released(test) else None,
             "total_marks": test.total_marks}
            for attempt, test in rows]

@router.get("/attempts/{attempt_id}/review")
def review_attempt(attempt_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    attempt = db.scalar(select(TestAttempt).where(TestAttempt.id == attempt_id,
                                                   TestAttempt.user_id == user.id))
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")
    if attempt.status == "in_progress":
        raise HTTPException(status_code=409, detail="Results are available after submission")
    test = db.get(Test, attempt.test_id)
    if not result_is_released(test):
        raise HTTPException(status_code=403, detail="Results have not been released")
    items = db.execute(select(TestQuestion, Question).join(
        Question, Question.id == TestQuestion.question_id
    ).where(TestQuestion.test_id == attempt.test_id).order_by(TestQuestion.position)).all()
    answers = {a.test_question_id: a for a in db.scalars(
        select(AttemptAnswer).where(AttemptAnswer.attempt_id == attempt.id)).all()}
    reviewed = []
    for item, question in items:
        revision = db.scalar(select(QuestionRevision).where(
            QuestionRevision.question_id == item.question_id,
            QuestionRevision.version == item.question_version))
        snapshot = revision.snapshot if revision else {
            "prompt": question.prompt, "options": question.options,
            "correct_option_ids": question.correct_option_ids,
            "explanation": question.explanation, "subject": question.subject,
            "topic": question.topic, "question_type": question.question_type,
        }
        answer = answers.get(item.id)
        selected = answer.selected_option_ids if answer else []
        correct_ids = snapshot["correct_option_ids"]
        reviewed.append({
            "test_question_id": item.id, "position": item.position,
            "prompt": snapshot["prompt"], "options": snapshot["options"],
            "selected_option_ids": selected, "is_marked_for_review": answer.is_marked_for_review if answer else False,
            **({"correct_option_ids": correct_ids, "is_correct": bool(selected) and set(selected) == set(correct_ids)} if test.answer_key_visible else {}),
            **({"explanation": snapshot.get("explanation")} if test.explanations_visible else {}),
            "subject": snapshot.get("subject"),
            "topic": snapshot.get("topic"), "marks": item.marks,
            "negative_marks": item.negative_marks,
        })
    return {"attempt_id": attempt.id, "status": attempt.status, "score": attempt.score,
            "correct_count": attempt.correct_count, "incorrect_count": attempt.incorrect_count,
            "unanswered_count": attempt.unanswered_count, "questions": reviewed}
