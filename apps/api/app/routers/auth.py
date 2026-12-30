from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import get_settings
from app.dependencies import get_current_user, get_db
from app.models import User, UserSession, OneTimeToken
from app.security import create_opaque_token, digest_token, hash_password, verify_password
from app.services.email import send_account_email

router = APIRouter(prefix="/auth", tags=["authentication"])
SESSION_HOURS = 12
VERIFY_HOURS = 24
RESET_MINUTES = 30

class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class RegisterInput(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=128)

class EmailInput(BaseModel):
    email: EmailStr

class TokenInput(BaseModel):
    token: str = Field(min_length=20, max_length=512)

class ResetInput(TokenInput):
    password: str = Field(min_length=12, max_length=128)

class UserProfile(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    email_verified: bool

def _issue_token(db: Session, user: User, purpose: str, lifetime: timedelta) -> str:
    raw = create_opaque_token()
    db.add(OneTimeToken(user_id=user.id, token_hash=digest_token(raw), purpose=purpose,
                        expires_at=datetime.now(timezone.utc) + lifetime))
    return raw

def _consume_token(db: Session, raw: str, purpose: str) -> OneTimeToken:
    try:
        hashed = digest_token(raw)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid or expired link")
    token = db.scalar(select(OneTimeToken).where(OneTimeToken.token_hash == hashed,
                                                  OneTimeToken.purpose == purpose))
    now = datetime.now(timezone.utc)
    if not token or token.consumed_at or (token.expires_at.replace(tzinfo=timezone.utc) if token.expires_at.tzinfo is None else token.expires_at) <= now:
        raise HTTPException(status_code=400, detail="Invalid or expired link")
    return token

@router.post("/register", status_code=201)
def register(payload: RegisterInput, db: Session = Depends(get_db)):
    settings = get_settings()
    email = str(payload.email).strip().lower()
    if not settings.smtp_host or not settings.smtp_from:
        raise HTTPException(status_code=503, detail="Email delivery is not configured yet")
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, full_name=payload.full_name.strip(), password_hash=hash_password(payload.password))
    db.add(user)
    db.flush()
    raw = _issue_token(db, user, "email_verification", timedelta(hours=VERIFY_HOURS))
    db.commit()
    try:
        send_account_email(email, "Verify your BOOKESH email",
                           f"Verify your BOOKESH account using this link: {settings.web_origin.rstrip('/')}/verify-email?token={raw}\nThis link expires in 24 hours.")
    except Exception:
        db.delete(user)
        db.commit()
        raise HTTPException(status_code=503, detail="Verification email could not be sent. Please try again later.")
    return {"message": "Verification email sent. Check your inbox."}

@router.post("/verify-email")
def verify_email(payload: TokenInput, db: Session = Depends(get_db)):
    token = _consume_token(db, payload.token, "email_verification")
    user = db.get(User, token.user_id)
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired link")
    token.consumed_at = datetime.now(timezone.utc)
    user.email_verified_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Email verified. You can now sign in."}

@router.post("/forgot-password")
def forgot_password(payload: EmailInput, db: Session = Depends(get_db)):
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_from:
        raise HTTPException(status_code=503, detail="Email delivery is not configured yet")
    user = db.scalar(select(User).where(User.email == str(payload.email).strip().lower(), User.is_active.is_(True)))
    if user and user.email_verified_at:
        now = datetime.now(timezone.utc)
        db.query(OneTimeToken).filter(OneTimeToken.user_id == user.id, OneTimeToken.purpose == "password_reset", OneTimeToken.consumed_at.is_(None)).update({"consumed_at": now})
        raw = _issue_token(db, user, "password_reset", timedelta(minutes=RESET_MINUTES))
        db.commit()
        try:
            send_account_email(user.email, "Reset your BOOKESH password",
                               f"Reset your BOOKESH password using this link: {settings.web_origin.rstrip('/')}/reset-password?token={raw}\nThis link expires in 30 minutes. If you did not request this, ignore this email.")
        except Exception:
            raise HTTPException(status_code=503, detail="Password reset email could not be sent")
    return {"message": "If an eligible account exists, password reset instructions have been sent."}

@router.post("/reset-password")
def reset_password(payload: ResetInput, db: Session = Depends(get_db)):
    token = _consume_token(db, payload.token, "password_reset")
    user = db.get(User, token.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="Invalid or expired link")
    user.password_hash = hash_password(payload.password)
    token.consumed_at = datetime.now(timezone.utc)
    db.query(UserSession).filter(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()
    return {"message": "Password updated. Please sign in again."}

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
