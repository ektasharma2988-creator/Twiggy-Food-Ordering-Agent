
from pydantic import BaseModel, Field, ConfigDict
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

    address_line1: str = Field(min_length=5, max_length=250)
    address_line2: Optional[str] = Field(default="", max_length=250)
    landmark: Optional[str] = Field(default="", max_length=150)

    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    postal_code: str = Field(min_length=6, max_length=10)

    delivery_instructions: Optional[str] = Field(
        default="",
        max_length=500
    )

    is_default: bool = False


class DeliveryAddressUpdate(BaseModel):
    label: Optional[str] = Field(default=None, min_length=1, max_length=50)
    recipient_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    phone: Optional[str] = Field(default=None, min_length=10, max_length=15)

    address_line1: Optional[str] = Field(default=None, min_length=5, max_length=250)
    address_line2: Optional[str] = Field(default=None, max_length=250)
    landmark: Optional[str] = Field(default=None, max_length=150)

    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    state: Optional[str] = Field(default=None, min_length=2, max_length=100)
    postal_code: Optional[str] = Field(default=None, min_length=6, max_length=10)

    delivery_instructions: Optional[str] = Field(default=None, max_length=500)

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

    city: str
    state: str
    postal_code: str

    delivery_instructions: str
    is_default: bool
