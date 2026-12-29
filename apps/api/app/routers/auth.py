from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import get_settings
from app.dependencies import get_current_user, get_db
from app.models import User, UserSession
from app.security import create_opaque_token, digest_token, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])
SESSION_HOURS = 12

class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class UserProfile(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    email_verified: bool

@router.post("/login", response_model=UserProfile)
def login(payload: LoginInput, response: Response, db: Session = Depends(get_db)):
    email = str(payload.email).strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is incorrect")
    if not user.email_verified_at:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Please verify your email before signing in")
    raw_token = create_opaque_token()
    db.add(UserSession(user_id=user.id, token_hash=digest_token(raw_token),
                       expires_at=datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)))
    db.commit()
    settings = get_settings()
    response.set_cookie("bookesh_session", raw_token, max_age=SESSION_HOURS * 3600,
                        httponly=True, secure=settings.app_env == "production",
                        samesite="strict", path="/")
    return UserProfile(id=user.id, email=user.email, full_name=user.full_name,
                       role=user.role, email_verified=True)

@router.get("/me", response_model=UserProfile)
def me(user: User = Depends(get_current_user)):
    return UserProfile(id=user.id, email=user.email, full_name=user.full_name,
                       role=user.role, email_verified=user.email_verified_at is not None)

@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw_token = request.cookies.get("bookesh_session")
    if raw_token:
        session = db.scalar(select(UserSession).where(UserSession.token_hash == digest_token(raw_token)))
        if session and session.revoked_at is None:
            session.revoked_at = datetime.now(timezone.utc)
            db.commit()
    response.delete_cookie("bookesh_session", path="/", httponly=True, samesite="strict")
