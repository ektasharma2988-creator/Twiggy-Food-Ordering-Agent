
from backend.app.core.cities import SUPPORTED_CITIES, normalize_city
from pydantic import field_validator, BaseModel, Field, ConfigDict, EmailStr
from typing import Optional, Literal
from backend.app.schemas.location import LocationIn


# --------------------------------------------------
# CUSTOMER REGISTRATION
def require_supported_city(value: str) -> str:
    city = normalize_city(value)
    if city is None:
        raise ValueError("Choose one of: " + ", ".join(SUPPORTED_CITIES))
    return city


# --------------------------------------------------

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    # Chosen on the sign-up page. The city is worked out from it.
    location: LocationIn

    diet: Literal["veg", "nonveg", "jain", "none"] = "veg"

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

    @field_validator("city")
    @classmethod
    def canonical_city(cls, value):
        # Older accounts typed their city, e.g. "Bangalore".
        return normalize_city(value) or value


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

    city: Optional[str] = None

    @field_validator("city")
    @classmethod
    def supported_city(cls, value):
        return value if value is None else require_supported_city(value)

    diet: Optional[Literal["veg", "nonveg", "jain", "none"]] = None

    allergens: Optional[list[str]] = None

    budget: Optional[int] = Field(default=None, ge=0)
