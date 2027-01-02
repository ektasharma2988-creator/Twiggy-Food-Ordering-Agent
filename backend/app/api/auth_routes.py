import os
import time

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import jwt
from pydantic import BaseModel, Field
from typing import Literal

from backend.app.core.database import get_db
from backend.app.core.location import store_location
from backend.app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)
from backend.app.models.entities import User
from backend.app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    TokenResponse,
    UserResponse,
    ProfileUpdateRequest
)


# Recent failures per email. Kept in memory, so it resets on restart.
FAILED_LOGINS: dict[str, list[float]] = {}

router = APIRouter(
    prefix="/api/auth",
    tags=["Customer Authentication"]
)

eval_router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


class EvaluationProfile(BaseModel):
    diet: Literal["veg", "nonveg", "jain", "none"] = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(default="Hyderabad", min_length=2, max_length=100)
    budget: int = Field(default=500, ge=0)


@eval_router.post("/token")
def create_evaluation_token(profile: EvaluationProfile):
    # Hands out a login without signing up, so it is for local testing only.
    if os.getenv("ENABLE_EVAL_TOKEN", "").lower() != "true":
        raise HTTPException(404, "Not Found")
    from backend.app.core.database import get_db
    db = next(get_db())
    try:
        unique = str(uuid4())
        customer = User(
            id=unique,
            name="Evaluation Customer",
            email=f"eval-{unique}@example.com",
            password_hash=hash_password(uuid4().hex),
            city=profile.city.strip(),
            diet=profile.diet,
            allergens=profile.allergens,
            budget=profile.budget,
            is_active=True,
            email_verified=False
        )
        db.add(customer)
        db.commit()
        db.refresh(customer)
        return {"token": create_access_token(customer.id)}
    finally:
        db.close()

bearer_scheme = HTTPBearer(auto_error=False)


# --------------------------------------------------
# AUTHENTICATED CUSTOMER DEPENDENCY
# --------------------------------------------------

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")

        if not user_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication token."
            )

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="Authentication token has expired."
        )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token."
        )

    user = db.query(User).filter(User.id == user_id).first()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="Customer account is unavailable."
        )

    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    """The signed-in customer, or None when no token was sent."""
    if credentials is None:
        return None
    return get_current_user(credentials, db)


# --------------------------------------------------
# CUSTOMER REGISTRATION
# --------------------------------------------------

@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED
)
def register_customer(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    normalized_email = str(request.email).strip().lower()

    existing_user = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    customer = User(
        id=str(uuid4()),
        name=request.name.strip(),
        email=normalized_email,
        password_hash=hash_password(request.password),
        diet=request.diet,
        allergens=request.allergens,
        budget=request.budget,
        is_active=True,
        email_verified=False
    )

    try:
        db.add(customer)
        store_location(db, customer, request.location)
        db.commit()
        db.refresh(customer)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists."
        )

    access_token = create_access_token(customer.id)

    return TokenResponse(
        access_token=access_token,
        user=customer
    )


# --------------------------------------------------
# CUSTOMER LOGIN
# --------------------------------------------------

@router.post("/login", response_model=TokenResponse)
def login_customer(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    normalized_email = str(request.email).strip().lower()
    failures = [t for t in FAILED_LOGINS.get(normalized_email, []) if time.monotonic() - t < 900]
    if len(failures) >= 10:
        raise HTTPException(429, "Too many failed attempts. Try again in 15 minutes.")

    customer = (
        db.query(User)
        .filter(User.email == normalized_email)
        .first()
    )

    if (
        customer is None
        or customer.password_hash is None
        or not verify_password(
            request.password,
            customer.password_hash
        )
    ):
        FAILED_LOGINS[normalized_email] = failures + [time.monotonic()]
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password."
        )

    if not customer.is_active:
        raise HTTPException(
            status_code=403,
            detail="This customer account is inactive."
        )

    FAILED_LOGINS.pop(normalized_email, None)
    access_token = create_access_token(customer.id)

    return TokenResponse(
        access_token=access_token,
        user=customer
    )


# --------------------------------------------------
# GET CURRENT CUSTOMER PROFILE
# --------------------------------------------------

@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


# --------------------------------------------------
# UPDATE CURRENT CUSTOMER PROFILE
# --------------------------------------------------

@router.put("/me", response_model=UserResponse)
def update_my_profile(
    request: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    update_data = request.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()

        setattr(current_user, field, value)

    try:
        db.commit()
        db.refresh(current_user)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update customer profile."
        )

    return current_user
