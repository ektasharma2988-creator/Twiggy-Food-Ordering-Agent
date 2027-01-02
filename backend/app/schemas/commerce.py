
from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Optional


# --------------------------------------------------
# CART SCHEMAS
# --------------------------------------------------

class CartAddRequest(BaseModel):
    dish_id: int
    quantity: int = Field(default=1, ge=1, le=20)


# --------------------------------------------------
# CHECKOUT SCHEMAS
# --------------------------------------------------

class PreviewRequest(BaseModel):
    address_id: int = Field(gt=0)


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirmed_high_value: bool = False


class CancelOrderRequest(BaseModel):
    reason: str = Field(
        default="Customer requested cancellation",
        max_length=500
    )


# --------------------------------------------------
# DELIVERY ADDRESS SCHEMAS
# --------------------------------------------------

class DeliveryAddressCreate(BaseModel):
    label: str = Field(default="Home", min_length=1, max_length=50)
    recipient_name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=10, max_length=15)

    address_line1: str = Field(min_length=1, max_length=250)
    address_line2: str = Field(min_length=2, max_length=250)
    landmark: Optional[str] = Field(default="", max_length=150)
    building: Optional[str] = Field(default="", max_length=150)

    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    postal_code: str = Field(min_length=6, max_length=6, pattern=r"^[0-9]{6}$")

    delivery_instructions: Optional[str] = Field(
        default="",
        max_length=500
    )

    latitude: Optional[float] = Field(default=None, ge=6, le=38)
    longitude: Optional[float] = Field(default=None, ge=68, le=98)
    is_default: bool = False

    @field_validator("phone")
    @classmethod
    def validate_indian_mobile(cls, value: str):
        digits = "".join(character for character in value if character.isdigit())
        if len(digits) != 10 or digits[0] not in "6789":
            raise ValueError("Enter a valid 10-digit Indian mobile number")
        return digits

    @field_validator("recipient_name", "address_line2", "city", "state")
    @classmethod
    def validate_text(cls, value: str):
        if not value or not any(character.isalpha() for character in value):
            raise ValueError("Value must contain text")
        return value.strip()


class DeliveryAddressUpdate(BaseModel):
    label: Optional[str] = Field(default=None, min_length=1, max_length=50)
    recipient_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=10, max_length=15)

    address_line1: Optional[str] = Field(default=None, min_length=1, max_length=250)
    address_line2: Optional[str] = Field(default=None, min_length=2, max_length=250)
    landmark: Optional[str] = Field(default=None, max_length=150)
    building: Optional[str] = Field(default=None, max_length=150)

    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    state: Optional[str] = Field(default=None, min_length=2, max_length=100)
    postal_code: Optional[str] = Field(default=None, min_length=6, max_length=6, pattern=r"^[0-9]{6}$")

    delivery_instructions: Optional[str] = Field(default=None, max_length=500)

    latitude: Optional[float] = Field(default=None, ge=6, le=38)
    longitude: Optional[float] = Field(default=None, ge=68, le=98)
    is_default: Optional[bool] = None


# --------------------------------------------------
# DELIVERY ADDRESS RESPONSE
# --------------------------------------------------

class DeliveryAddressResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: str
    label: str
    recipient_name: str
    phone: str

    address_line1: str
    address_line2: str
    landmark: str
    building: str = ""

    city: str
    state: str
    postal_code: str

    delivery_instructions: str
    is_default: bool
    latitude: Optional[float] = None
    longitude: Optional[float] = None
