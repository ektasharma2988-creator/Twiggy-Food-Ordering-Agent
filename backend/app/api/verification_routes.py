"""Verify an email or phone with a one-time code, or log in with one."""
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.auth_routes import get_current_user
from backend.app.core import otp
from backend.app.core.database import get_db
from backend.app.core.security import create_access_token
from backend.app.models.entities import AccountPhone, OtpCode, User
from backend.app.schemas.auth import TokenResponse

router = APIRouter(prefix="/api/auth", tags=["Verification"])

LIFETIME = timedelta(minutes=10)
MAX_ATTEMPTS = 5
MAX_PER_HOUR = 5
RESEND_AFTER = timedelta(seconds=60)
PHONE = r"^[6-9][0-9]{9}$"


class SendRequest(BaseModel):
    channel: Literal["email", "phone"]
    phone: str | None = Field(default=None, pattern=PHONE)


class CodeRequest(BaseModel):
    code: str = Field(pattern=r"^[0-9]{6}$")


class LoginCodeRequest(BaseModel):
    """An email address, or a 10-digit mobile number."""

    identifier: str = Field(min_length=5, max_length=254)


class CodeLoginRequest(LoginCodeRequest, CodeRequest):
    pass


def _now():
    return datetime.now(timezone.utc)


def _utc(value):
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _require(channel):
    if channel not in otp.channels():
        raise HTTPException(503, f"Codes by {channel} are not set up on this server.")


def _issue(db, user, channel, destination):
    recent = [
        row for row in db.query(OtpCode).filter(OtpCode.user_id == user.id).all()
        if _now() - _utc(row.created_at) < timedelta(hours=1)
    ]
    if len(recent) >= MAX_PER_HOUR or any(not r.used and _now() - _utc(r.created_at) < RESEND_AFTER for r in recent):
        raise HTTPException(429, "Please wait before asking for another code.")
    code = otp.new_code()
    db.query(OtpCode).filter(OtpCode.user_id == user.id).update({"used": True})
    row = OtpCode(user_id=user.id, channel=channel, destination=destination,
                  code_hash=otp.code_hash(code, destination), created_at=_now())
    db.add(row)
    db.commit()
    try:
        otp.send_code(channel, destination, code)
    except OSError:
        db.delete(row)
        db.commit()
        raise HTTPException(502, "The code could not be sent. Try again shortly.")


def _redeem(db, user_id, code, channel=None):
    """Return the matching code row and mark it used, or raise."""
    row = db.query(OtpCode).filter(OtpCode.user_id == user_id, OtpCode.used.is_(False)).order_by(
        OtpCode.id.desc()).first()
    wrong = HTTPException(400, "That code is wrong or has expired.")
    if (not row or (channel and row.channel != channel) or row.attempts >= MAX_ATTEMPTS
            or _now() - _utc(row.created_at) > LIFETIME):
        raise wrong
    if otp.code_hash(code, row.destination) != row.code_hash:
        row.attempts += 1
        db.commit()
        raise wrong
    row.used = True
    return row


def _status(db, user):
    phone = db.get(AccountPhone, user.id)
    return {
        "channels": otp.channels(),
        "required": otp.verification_needed(db, user),
        "email": user.email,
        "email_verified": bool(user.email_verified),
        "phone": phone.phone if phone else None,
        "phone_verified": bool(phone and phone.verified),
    }


def _phone_owner(db, number):
    return db.query(AccountPhone).filter(AccountPhone.phone == number, AccountPhone.verified.is_(True)).first()


@router.get("/verification")
def verification_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _status(db, user)


@router.post("/verification/send")
def send_verification(
    payload: SendRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    _require(payload.channel)
    if payload.channel == "email":
        destination = user.email
    else:
        saved = db.get(AccountPhone, user.id)
        destination = payload.phone or (saved.phone if saved else None)
        if not destination:
            raise HTTPException(422, "Enter your 10-digit mobile number.")
        owner = _phone_owner(db, destination)
        if owner and owner.user_id != user.id:
            raise HTTPException(409, "This number is verified on another account.")
    _issue(db, user, payload.channel, destination)
    return {"message": f"Code sent to your {payload.channel}."}


@router.post("/verification/confirm")
def confirm_verification(
    payload: CodeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    row = _redeem(db, user.id, payload.code)
    if row.channel == "email":
        user.email_verified = True
    else:
        owner = _phone_owner(db, row.destination)
        if owner and owner.user_id != user.id:
            raise HTTPException(409, "This number is verified on another account.")
        saved = db.get(AccountPhone, user.id) or AccountPhone(user_id=user.id)
        saved.phone, saved.verified = row.destination, True
        db.add(saved)
    db.commit()
    return _status(db, user)


def _account(db, identifier):
    """Only a verified email or phone can be used to log in with a code."""
    identifier = identifier.strip().lower()
    if "@" in identifier:
        user = db.query(User).filter(User.email == identifier, User.email_verified.is_(True)).first()
        return user, "email", identifier
    owner = _phone_owner(db, identifier)
    return (db.get(User, owner.user_id) if owner else None), "phone", identifier


@router.get("/code-channels")
def code_channels():
    return {"channels": otp.channels()}


@router.post("/code/send")
def send_login_code(payload: LoginCodeRequest, db: Session = Depends(get_db)):
    user, channel, destination = _account(db, payload.identifier)
    _require(channel)
    if user and user.is_active:
        try:
            _issue(db, user, channel, destination)
        except HTTPException as error:
            # Same reply whether or not the account exists.
            if error.status_code != 429:
                raise
    return {"message": "If that is verified on an account, a code is on its way."}


@router.post("/code/login", response_model=TokenResponse)
def login_with_code(payload: CodeLoginRequest, db: Session = Depends(get_db)):
    user, channel, _ = _account(db, payload.identifier)
    if not user or not user.is_active:
        raise HTTPException(400, "That code is wrong or has expired.")
    _redeem(db, user.id, payload.code, channel)
    db.commit()
    return TokenResponse(access_token=create_access_token(user.id), user=user)
