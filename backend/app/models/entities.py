
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    ForeignKey,
    DateTime,
    JSON
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.core.database import Base


class DeliveryCoverage(Base):
    __tablename__ = "delivery_coverage"

    id = Column(Integer, primary_key=True, index=True)
    postal_code = Column(String(6), unique=True, nullable=False, index=True)
    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    estimated_delivery_minutes = Column(Integer, nullable=False, default=45)
    is_active = Column(Boolean, nullable=False, default=True)


# --------------------------------------------------
# USER
# --------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)

    # Customer profile
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=True)
    city = Column(String, default="Hyderabad")
    diet = Column(String, default="veg")
    allergens = Column(JSON, default=list)
    budget = Column(Integer, default=500)

    # Authentication
    password_hash = Column(String, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)

    # Existing relationships
    carts = relationship("Cart", back_populates="user")
    orders = relationship("Order", back_populates="user")

    addresses = relationship(
        "DeliveryAddress",
        back_populates="user",
        cascade="all, delete-orphan"
    )


class AddressPin(Base):
    __tablename__ = "address_pins"

    address_id = Column(Integer, ForeignKey("delivery_addresses.id", ondelete="CASCADE"), primary_key=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)


class AddressDetail(Base):
    __tablename__ = "address_details"

    address_id = Column(Integer, ForeignKey("delivery_addresses.id", ondelete="CASCADE"), primary_key=True)
    building = Column(String, default="")


class RestaurantDelivery(Base):
    """How far one restaurant delivers, when it differs from the default."""

    __tablename__ = "restaurant_delivery"

    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), primary_key=True)
    radius_km = Column(Float, nullable=False)


class OrderCharge(Base):
    __tablename__ = "order_charges"

    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    subtotal = Column(Float, nullable=False)
    delivery_fee = Column(Float, nullable=False)
    tax = Column(Float, nullable=False)


class AccountPhone(Base):
    __tablename__ = "account_phones"

    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    phone = Column(String, nullable=False, index=True)
    verified = Column(Boolean, nullable=False, default=False)


class OtpCode(Base):
    __tablename__ = "otp_codes"

    id = Column(Integer, primary_key=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    channel = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    code_hash = Column(String, nullable=False)
    attempts = Column(Integer, nullable=False, default=0)
    used = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class OrderEvent(Base):
    """When an order reached each status."""

    __tablename__ = "order_events"

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class OrderPartner(Base):
    """The delivery partner staff assigned to an order."""

    __tablename__ = "order_partners"

    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), primary_key=True)
    name = Column(String, nullable=False)
    phone = Column(String, nullable=False)


class SavedLocation(Base):
    """The place a customer is browsing from. A new table, so no migration is needed."""

    __tablename__ = "user_locations"

    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    label = Column(String, nullable=False)
    locality = Column(String, default="")
    city = Column(String, default="")
    state = Column(String, default="")
    postal_code = Column(String, default="")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)


# --------------------------------------------------
# DELIVERY ADDRESS
# --------------------------------------------------

class DeliveryAddress(Base):
    __tablename__ = "delivery_addresses"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        String,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    label = Column(String, nullable=False, default="Home")
    recipient_name = Column(String, nullable=False)
    phone = Column(String, nullable=False)

    address_line1 = Column(String, nullable=False)
    address_line2 = Column(String, default="")
    landmark = Column(String, default="")

    city = Column(String, nullable=False)
    state = Column(String, nullable=False)
    postal_code = Column(String, nullable=False)

    delivery_instructions = Column(String, default="")
    is_default = Column(Boolean, default=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user = relationship(
        "User",
        back_populates="addresses"
    )

    # The map pin lives in its own table so existing databases need no migration.
    detail = relationship("AddressDetail", uselist=False, cascade="all, delete-orphan", lazy="joined")

    @property
    def building(self):
        return (self.detail.building if self.detail else "") or ""

    @building.setter
    def building(self, value):
        self.detail = self.detail or AddressDetail()
        self.detail.building = value or ""

    pin = relationship("AddressPin", uselist=False, cascade="all, delete-orphan", lazy="joined")

    def _set_pin(self, field, value):
        if self.pin is None:
            if value is None:
                return
            self.pin = AddressPin()
        setattr(self.pin, field, value)

    @property
    def latitude(self):
        return self.pin.latitude if self.pin else None

    @latitude.setter
    def latitude(self, value):
        self._set_pin("latitude", value)

    @property
    def longitude(self):
        return self.pin.longitude if self.pin else None

    @longitude.setter
    def longitude(self, value):
        self._set_pin("longitude", value)


# --------------------------------------------------
# RESTAURANT
# --------------------------------------------------

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    cuisine = Column(String, nullable=False)
    city = Column(String, nullable=False)
    address = Column(String, default="")
    rating = Column(Float, default=0)
    is_open = Column(Boolean, default=True)
    accepts_orders = Column(Boolean, default=True)
    avg_prep_minutes = Column(Integer, default=20)
    distance_km = Column(Float, default=2)
    description = Column(String, default="")

    # Additional restaurant catalogue attributes
    phone = Column(String, default="")
    image_url = Column(String, default="")
    opening_time = Column(String, default="09:00")
    closing_time = Column(String, default="23:00")
    minimum_order = Column(Float, default=0)
    delivery_fee = Column(Float, default=0)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    tags = Column(JSON, default=list)
    is_sample = Column(Boolean, default=True)

    delivery = relationship("RestaurantDelivery", uselist=False, cascade="all, delete-orphan", lazy="selectin")

    dishes = relationship(
        "Dish",
        back_populates="restaurant",
        cascade="all, delete-orphan"
    )


# --------------------------------------------------
# DISH
# --------------------------------------------------

class Dish(Base):
    __tablename__ = "dishes"

    id = Column(Integer, primary_key=True, index=True)

    restaurant_id = Column(
        Integer,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name = Column(String, nullable=False)
    description = Column(String, default="")
    price = Column(Float, nullable=False)
    is_veg = Column(Boolean, default=True)
    is_jain_friendly = Column(Boolean, default=False)
    spice_level = Column(String, default="medium")
    allergens = Column(JSON, default=list)
    prep_time_minutes = Column(Integer, default=15)
    available = Column(Boolean, default=True)

    # Dish category: Starter, Main Course, Rice, Bread, etc.
    category = Column(String, default="Main Course")

    # NEW: Dish cuisine for cuisine-based discovery
    # Examples: North Indian, South Indian, Chinese,
    # Pizza, Biryani, Healthy, Desserts
    cuisine = Column(
        String,
        default="Indian",
        index=True
    )

    # Additional dish catalogue attributes
    image_url = Column(String, default="")
    ingredients = Column(JSON, default=list)
    portion_size = Column(String, default="1 serving")
    calories = Column(Integer, default=0)
    protein_g = Column(Float, default=0)
    carbs_g = Column(Float, default=0)
    fat_g = Column(Float, default=0)
    customization_options = Column(JSON, default=list)
    add_ons = Column(JSON, default=list)
    is_sample = Column(Boolean, default=True)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )


# --------------------------------------------------
# CART
# --------------------------------------------------

class Cart(Base):
    __tablename__ = "carts"

    id = Column(Integer, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="carts")

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )


# --------------------------------------------------
# CART ITEM
# --------------------------------------------------

class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True)
    cart_id = Column(Integer, ForeignKey("carts.id"))
    dish_id = Column(Integer, ForeignKey("dishes.id"))
    quantity = Column(Integer, default=1)

    cart = relationship("Cart", back_populates="items")
    dish = relationship("Dish")


# --------------------------------------------------
# ORDER
# --------------------------------------------------

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True)

    user_id = Column(
        String,
        ForeignKey("users.id")
    )

    confirmation_id = Column(
        String,
        unique=True,
        nullable=True
    )

    status = Column(String, default="PLACED")
    total = Column(Float, default=0)

    # Link to selected saved delivery address
    delivery_address_id = Column(
        Integer,
        ForeignKey(
            "delivery_addresses.id",
            ondelete="SET NULL"
        ),
        nullable=True
    )

    # Historical delivery address snapshot
    delivery_address_snapshot = Column(
        JSON,
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user = relationship(
        "User",
        back_populates="orders"
    )

    delivery_address = relationship(
        "DeliveryAddress"
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


# --------------------------------------------------
# ORDER ITEM
# --------------------------------------------------

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id")
    )

    dish_id = Column(
        Integer,
        ForeignKey("dishes.id")
    )

    dish_name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    quantity = Column(Integer, default=1)

    order = relationship(
        "Order",
        back_populates="items"
    )
