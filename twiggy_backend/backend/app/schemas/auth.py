
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import Optional, Literal


# --------------------------------------------------
# CUSTOMER REGISTRATION
# --------------------------------------------------

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    city: str = Field(default="Hyderabad", min_length=2, max_length=100)

    diet: Literal["veg", "nonveg", "jain"] = "veg"

    allergens: list[str] = Field(default_factory=list)

    budget: int = Field(default=500, ge=0)


# --------------------------------------------------
# CUSTOMER LOGIN
# --------------------------------------------------

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


# --------------------------------------------------
# AUTHENTICATED CUSTOMER RESPONSE
# --------------------------------------------------

class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: Optional[str] = None
    city: str
    diet: str
    allergens: list[str]
    budget: int
    is_active: bool
    email_verified: bool


# --------------------------------------------------
# TOKEN RESPONSE
# --------------------------------------------------

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --------------------------------------------------
# PROFILE UPDATE
# --------------------------------------------------

class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)

    city: Optional[str] = Field(default=None, min_length=2, max_length=100)

    diet: Optional[Literal["veg", "nonveg", "jain"]] = None

    allergens: Optional[list[str]] = None

    budget: Optional[int] = Field(default=None, ge=0)
