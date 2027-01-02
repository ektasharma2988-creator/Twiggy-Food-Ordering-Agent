
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.api.auth_routes import get_current_user, get_optional_user
from backend.app.core.diet import dish_allowed
from backend.app.core.geocoding import haversine_km
from backend.app.core.delivery import check_delivery as check_distance, delivery_radius, is_demo, is_located
from backend.app.core.otp import verification_needed
from backend.app.core.pricing import delivery_fee, gst
from backend.app.api.tracking_routes import CANCELLABLE, record_event
from backend.app.core.geo import CITY_CENTRES
from backend.app.core.cities import SUPPORTED_CITIES

from backend.app.models.entities import (
    User,
    DeliveryAddress,
    DeliveryCoverage,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
    OrderCharge,
    OrderItem
)

from backend.app.schemas.commerce import (
    CartAddRequest,
    PreviewRequest,
    PlaceOrderRequest,
    CancelOrderRequest,
    DeliveryAddressCreate,
    DeliveryAddressUpdate,
    DeliveryAddressResponse
)

router = APIRouter(prefix="/api", tags=["Twiggy Commerce"])


def validate_delivery_address(address: DeliveryAddress):
    if not address.recipient_name or not address.phone or not address.address_line1:
        raise HTTPException(400, "Please complete all mandatory address fields.")
    digits = "".join(character for character in address.phone if character.isdigit())
    if len(digits) != 10 or digits[0] not in "6789":
        raise HTTPException(400, "Please enter a valid mobile number.")
    if not address.address_line2 or not address.city or not address.state:
        raise HTTPException(400, "Please complete all mandatory address fields.")
    if not address.postal_code or not address.postal_code.isdigit() or len(address.postal_code) != 6:
        raise HTTPException(400, "Please enter a valid 6-digit PIN code.")


def validate_delivery_coverage(address: DeliveryAddress, db: Session):
    coverage = db.query(DeliveryCoverage).filter(
        DeliveryCoverage.postal_code == address.postal_code,
        DeliveryCoverage.is_active.is_(True),
    ).first()
    if coverage:
        if coverage.city and coverage.city.lower() != address.city.strip().lower():
            raise HTTPException(
                status_code=422,
                detail="Delivery is not available for this PIN code in the selected city.",
            )
        return coverage

    covered_pins = {
        pin.strip()
        for pin in os.getenv(
            "TWIGGY_DELIVERY_PIN_CODES",
            "500001,500002,500003,500032,500081",
        ).split(",")
        if pin.strip()
    }
    if address.postal_code not in covered_pins:
        raise HTTPException(
            status_code=422,
            detail="Delivery is not available at this PIN code.",
        )
    return None



def check_cart_delivery(db: Session, dishes, address: DeliveryAddress):
    """Refuse an address that cannot be served. Returns (minutes, distance_km).

    A restaurant with a known position is checked by distance, so the address
    needs a map pin. Sample restaurants are checked by PIN code.
    """
    restaurants = {d.restaurant.id: d.restaurant for d in dishes if d}.values()
    minutes, distances = [], []
    if any(not is_located(r) for r in restaurants):
        validate_delivery_coverage(address, db)
    for restaurant in restaurants:
        if is_located(restaurant):
            result = check_distance(restaurant, address)
            if not result["available"]:
                raise HTTPException(422, result["detail"])
            minutes.append(result["eta_minutes"])
            distances.append(result["distance_km"])
        else:
            minutes.append(restaurant.avg_prep_minutes + round(restaurant.distance_km * 3))
    return max(minutes, default=None), max(distances, default=None)


# --------------------------------------------------
# HELPER: GET OR CREATE CART
# --------------------------------------------------

def get_or_create_cart(db: Session, user_id: str):
    cart = db.query(Cart).filter(
        Cart.user_id == user_id
    ).first()

    if not cart:
        cart = Cart(user_id=user_id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


# --------------------------------------------------
# HELPER: DELIVERY ADDRESS SNAPSHOT
# --------------------------------------------------

def create_address_snapshot(address: DeliveryAddress):
    return {
        "label": address.label,
        "recipient_name": address.recipient_name,
        "phone": address.phone,
        "address_line1": address.address_line1,
        "address_line2": address.address_line2 or "",
        "landmark": address.landmark or "",
        "city": address.city,
        "state": address.state,
        "postal_code": address.postal_code,
        "latitude": address.latitude,
        "longitude": address.longitude,
        "building": address.building,
        "delivery_instructions": (
            address.delivery_instructions or ""
        )
    }


# --------------------------------------------------
# 1. SEARCH RESTAURANTS (PUBLIC)
# --------------------------------------------------

@router.get("/restaurants")
def search_restaurants(
    city: str = "",
    cuisine: str = "",
    dish_cuisine: str = "",
    name: str = "",
    restaurant_cuisine: str = "",
    search: str = "",
    jain: bool | None = None,
    veg: bool | None = None,
    max_price: float | None = None,
    min_rating: float = 0,
    limit: int = 200,
    offset: int = 0,
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    radius_km: float = Query(default=5, gt=0, le=10),
    include_city: bool = False,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user)
):
    if (lat is None) != (lng is None):
        raise HTTPException(422, "Send both lat and lng.")
    nearby = lat is not None
    city = city.strip() or (user.city if user else "Hyderabad")
    diet = user.diet if user else None
    restricted = diet in ("veg", "jain")
    query = db.query(Restaurant)
    if not nearby:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if restaurant_cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{restaurant_cuisine}%")
        )

    if name:
        query = query.filter(
            Restaurant.name.ilike(f"%{name}%")
        )

    if search:
        query = query.filter(
            or_(
                Restaurant.name.ilike(f"%{search}%"),
                Restaurant.cuisine.ilike(f"%{search}%"),
                Restaurant.dishes.any(
                    Dish.cuisine.ilike(f"%{search}%")
                )
            )
        )

    query = query.filter(
        Restaurant.rating >= min_rating,
        Restaurant.is_open == True,
        Restaurant.accepts_orders == True
    )

    if veg is not None or max_price is not None or dish_cuisine or jain is not None:
        query = query.filter(
            Restaurant.dishes.any(Dish.available == True)
        )

    start, size = max(offset, 0), max(1, min(limit, 1000))
    distances = {}
    if nearby:
        # With include_city, the city's restaurants that have no verified
        # position follow the measured ones. Other cities never do.
        unmeasured = []
        for candidate in query.order_by(Restaurant.id).all():
            if is_located(candidate):
                distance = haversine_km(lat, lng, candidate.latitude, candidate.longitude)
                if distance <= min(radius_km, delivery_radius(candidate)):
                    distances[candidate] = distance
            elif include_city and (candidate.city or "").strip().lower() == city.lower():
                unmeasured.append(candidate)
        # Paginate after the radius filter, nearest first.
        restaurants = (sorted(distances, key=distances.get) + unmeasured)[start:start + size]
    else:
        restaurants = query.offset(start).limit(size).all()
    results = []

    for restaurant in restaurants:
        dishes = [
            dish for dish in restaurant.dishes
            if dish.available
            and dish_allowed(diet, dish.is_veg, dish.is_jain_friendly)
        ]

        if veg is not None:
            dishes = [
                dish for dish in dishes
                if dish.is_veg == veg
            ]

        if jain is not None:
            dishes = [
                dish for dish in dishes
                if dish.is_jain_friendly == jain
            ]

        if dish_cuisine:
            dishes = [
                dish for dish in dishes
                if (dish.cuisine or "").lower() == dish_cuisine.lower()
            ]

        if max_price is not None:
            dishes = [
                dish for dish in dishes
                if dish.price <= max_price
            ]

        if (restricted or veg is not None or max_price is not None or dish_cuisine or jain is not None) and not dishes:
            continue

        if not nearby:
            distance_km = restaurant.distance_km
        else:
            distance_km = round(distances[restaurant], 2) if restaurant in distances else None
        # With no known distance this is the preparation time only.
        eta = restaurant.avg_prep_minutes + round((distance_km or 0) * 3)

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "cuisine": restaurant.cuisine,
            "city": restaurant.city,
            "address": restaurant.address,
            "rating": restaurant.rating,
            "eta_minutes": eta,
            "distance_km": distance_km,
            "is_open": restaurant.is_open,
            "image_url": restaurant.image_url or "",
            "is_demo": is_demo(restaurant),
            "is_sample": not is_located(restaurant) or bool(restaurant.is_sample),
        })
        located = is_located(restaurant)
        results[-1].update(
            latitude=restaurant.latitude if located else None,
            longitude=restaurant.longitude if located else None,
        )

        if dish_cuisine:
            results[-1]["matched_dishes"] = [
                {"id": dish.id, "name": dish.name, "price": dish.price, "is_veg": dish.is_veg}
                for dish in dishes
            ]

    return {
        "count": len(results),
        "offset": max(offset, 0),
        "limit": max(1, min(limit, 1000)),
        "restaurants": results
    }


@router.get("/cities")
def list_cities():
    return {"cities": SUPPORTED_CITIES, "centres": CITY_CENTRES}


@router.get("/delivery/check")
def check_delivery(postal_code: str, city: str, db: Session = Depends(get_db)):
    try:
        validate_delivery_coverage(DeliveryAddress(postal_code=postal_code, city=city), db)
    except HTTPException as error:
        return {"available": False, "detail": error.detail}
    return {"available": True, "detail": "We deliver to this PIN code."}


# --------------------------------------------------
# 2. GET RESTAURANT MENU (PUBLIC)
# --------------------------------------------------

@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: int,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user)
):
    restaurant = db.query(Restaurant).filter(
        Restaurant.id == restaurant_id
    ).first()

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    dishes = [
        {
            "id": dish.id,
            "name": dish.name,
            "description": dish.description,
            "price": dish.price,
            "is_veg": dish.is_veg,
            "is_jain_friendly": dish.is_jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens,
            "available": dish.available,
            "category": dish.category,
            "cuisine": dish.cuisine,
            "image_url": dish.image_url,
            "ingredients": dish.ingredients,
            "portion_size": dish.portion_size,
            "calories": dish.calories,
            "protein_g": dish.protein_g,
            "carbs_g": dish.carbs_g,
            "fat_g": dish.fat_g,
            "customization_options": dish.customization_options,
            "add_ons": dish.add_ons,
            "is_sample": dish.is_sample
        }
        for dish in restaurant.dishes
        if dish_allowed(user.diet if user else None, dish.is_veg, dish.is_jain_friendly)
    ]

    return {
        "restaurant": restaurant.name,
        "restaurant_id": restaurant.id,
        "city": restaurant.city,
        "is_open": restaurant.is_open,
        "accepts_orders": restaurant.accepts_orders,
        "total_dishes": len(dishes),
        "menu": dishes
    }


# --------------------------------------------------
# 3. ADD ITEM TO CART (AUTHENTICATED)
# --------------------------------------------------

@router.post("/cart/items")
def add_to_cart(
    request: CartAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user = current_user

    dish = db.query(Dish).filter(
        Dish.id == request.dish_id
    ).first()

    if not dish or not dish.available:
        raise HTTPException(404, "Dish unavailable")

    restaurant = db.query(Restaurant).filter(
        Restaurant.id == dish.restaurant_id
    ).first()

    if (
        not restaurant
        or not restaurant.is_open
        or not restaurant.accepts_orders
    ):
        raise HTTPException(400, "Restaurant is closed")

    if user.diet == "veg" and not dish.is_veg:
        raise HTTPException(
            400,
            "This dish violates your vegetarian diet"
        )

    if user.diet == "jain" and not dish.is_jain_friendly:
        raise HTTPException(
            400,
            "This dish is not marked Jain-friendly"
        )

    conflicts = (
        set(user.allergens or [])
        & set(dish.allergens or [])
    )

    if conflicts:
        raise HTTPException(
            400,
            f"Allergen conflict: {', '.join(sorted(conflicts))}"
        )

    cart = get_or_create_cart(db, user.id)

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish.id
    ).first()

    if item:
        new_quantity = item.quantity + request.quantity

        if new_quantity > 20:
            raise HTTPException(
                400,
                "Maximum quantity of 20 per dish exceeded"
            )

        item.quantity = new_quantity

    else:
        item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=request.quantity
        )
        db.add(item)

    db.commit()

    return {
        "message": "Item added to cart",
        "dish": dish.name,
        "quantity": item.quantity
    }


# --------------------------------------------------
# 4. VIEW CART (AUTHENTICATED)
# --------------------------------------------------

@router.get("/cart")
def view_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart = get_or_create_cart(db, current_user.id)

    items = []
    total = 0

    for item in cart.items:
        subtotal = item.dish.price * item.quantity
        total += subtotal

        items.append({
            "dish_id": item.dish_id,
            "name": item.dish.name,
            "restaurant_id": item.dish.restaurant_id,
            "restaurant_name": item.dish.restaurant.name if item.dish.restaurant else "",
            "image_url": item.dish.image_url or "",
            "price": item.dish.price,
            "quantity": item.quantity,
            "subtotal": subtotal
        })

    return {
        "user_id": current_user.id,
        "items": items,
        "count": sum(item["quantity"] for item in items),
        "subtotal": round(total, 2),
        "total": round(total, 2)
    }


# --------------------------------------------------
# 4A. UPDATE CART ITEM QUANTITY
# --------------------------------------------------

@router.put("/cart/items/{dish_id}/quantity/{quantity}")
def update_cart_item_quantity(
    dish_id: int,
    quantity: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if quantity < 1 or quantity > 20:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be between 1 and 20"
        )

    cart = get_or_create_cart(db, current_user.id)

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    item.quantity = quantity
    db.commit()

    return {
        "message": "Cart quantity updated",
        "dish_id": dish_id,
        "quantity": item.quantity
    }


# --------------------------------------------------
# 4B. REMOVE ONE CART ITEM
# --------------------------------------------------

@router.delete("/cart/items/{dish_id}")
def remove_cart_item(
    dish_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart = get_or_create_cart(db, current_user.id)

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Cart item not found"
        )

    db.delete(item)
    db.commit()

    return {
        "message": "Item removed from cart",
        "dish_id": dish_id
    }


# --------------------------------------------------
# 4C. CLEAR ENTIRE CART
# --------------------------------------------------

@router.delete("/cart")
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cart = get_or_create_cart(db, current_user.id)

    for item in cart.items:
        db.delete(item)

    db.commit()

    return {
        "message": "Cart cleared successfully"
    }


# --------------------------------------------------
# 5. PREVIEW ORDER (AUTHENTICATED)
# --------------------------------------------------

@router.post("/orders/preview")
def preview_order(
    request: PreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user = current_user

    address = db.query(DeliveryAddress).filter(
        DeliveryAddress.id == request.address_id,
        DeliveryAddress.user_id == user.id
    ).first()

    if not address:
        raise HTTPException(
            status_code=404,
            detail="Delivery address not found for this customer"
        )

    address_snapshot = create_address_snapshot(address)
    cart = get_or_create_cart(db, user.id)

    if not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    validate_delivery_address(address)
    estimated_minutes, distance = check_cart_delivery(db, [item.dish for item in cart.items], address)

    total = 0
    order_items = []

    for item in cart.items:
        dish = item.dish

        if not dish or not dish.available:
            raise HTTPException(
                400,
                "A dish in your cart is no longer available"
            )

        if user.diet == "veg" and not dish.is_veg:
            raise HTTPException(
                400,
                "Dietary restriction violated"
            )

        if user.diet == "jain" and not dish.is_jain_friendly:
            raise HTTPException(
                400,
                "Jain dietary restriction violated"
            )

        if set(user.allergens or []) & set(dish.allergens or []):
            raise HTTPException(
                400,
                f"Allergen conflict in {dish.name}"
            )

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if (
            not restaurant
            or not restaurant.is_open
            or not restaurant.accepts_orders
        ):
            raise HTTPException(
                400,
                f"{dish.name}'s restaurant is not accepting orders"
            )
        if not is_located(restaurant) and restaurant.city.strip().lower() != address.city.strip().lower():
            raise HTTPException(
                status_code=422,
                detail=f"{restaurant.name} does not deliver to {address.city}.",
            )

        subtotal = dish.price * item.quantity
        total += subtotal

        order_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "restaurant_name": restaurant.name,
            "price": dish.price,
            "quantity": item.quantity
        })

    subtotal = round(total, 2)
    fee, tax = delivery_fee(distance), gst(subtotal)
    payable = round(subtotal + fee + tax, 2)
    confirmation_id = str(uuid4())

    order = Order(
        user_id=user.id,
        confirmation_id=confirmation_id,
        status="PREVIEWED",
        total=payable,
        delivery_address_id=address.id,
        delivery_address_snapshot=address_snapshot
    )

    db.add(order)
    db.flush()

    for item in order_items:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item["dish_id"],
                dish_name=item["dish_name"],
                price=item["price"],
                quantity=item["quantity"]
            )
        )

    db.add(OrderCharge(order_id=order.id, subtotal=subtotal, delivery_fee=fee, tax=tax))
    db.commit()

    return {
        "message": "Order preview created. Confirmation required.",
        "confirmation_id": confirmation_id,
        "requires_additional_confirmation": payable > 2000,
        "additional_confirmation_message": (
            "Your order exceeds Rs 2,000. Please explicitly confirm the higher amount."
            if payable > 2000 else ""
        ),
        "expires_in_minutes": 10,
        "items": order_items,
        "total": subtotal,
        "subtotal": subtotal,
        "delivery_charge": fee,
        "taxes_or_fees": tax,
        "payable_total": payable,
        "estimated_delivery_minutes": estimated_minutes,
        "status": "WAITING_FOR_CONFIRMATION",
        "delivery_address": address_snapshot
    }


# --------------------------------------------------
# 6. PLACE ORDER (AUTHENTICATED)
# --------------------------------------------------

@router.post("/orders/place")
def place_order(
    request: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.confirmation_id == request.confirmation_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(404, "Invalid confirmation ID")

    if verification_needed(db, current_user):
        raise HTTPException(403, "Verify your email or phone on My Account before ordering.")

    if order.status != "PREVIEWED":
        raise HTTPException(
            400,
            "Order is not awaiting confirmation"
        )

    if order.total > 2000 and not request.confirmed_high_value:
        raise HTTPException(
            400,
            "Additional confirmation is required for orders above Rs 2,000",
        )

    now = datetime.now(timezone.utc)
    created = order.created_at

    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)

    if now > created + timedelta(minutes=10):
        order.status = "EXPIRED"
        db.commit()
        raise HTTPException(400, "Confirmation ID has expired")

    if not order.delivery_address_snapshot:
        raise HTTPException(
            400,
            "Order has no saved delivery address. Create a new checkout preview."
        )

    address = db.query(DeliveryAddress).filter(
        DeliveryAddress.id == order.delivery_address_id,
        DeliveryAddress.user_id == current_user.id,
    ).first()
    if address:
        validate_delivery_address(address)
        dishes = [db.get(Dish, item.dish_id) for item in order.items]
        check_cart_delivery(db, dishes, address)

    for item in order.items:
        dish = db.query(Dish).filter(
            Dish.id == item.dish_id
        ).first()

        if not dish or not dish.available:
            raise HTTPException(
                400,
                "An ordered dish is no longer available"
            )

        restaurant = db.query(Restaurant).filter(
            Restaurant.id == dish.restaurant_id
        ).first()

        if (
            not restaurant
            or not restaurant.is_open
            or not restaurant.accepts_orders
        ):
            raise HTTPException(
                400,
                "A restaurant is no longer accepting orders"
            )
        if (
            address and not is_located(restaurant)
            and restaurant.city.strip().lower() != address.city.strip().lower()
        ):
            raise HTTPException(
                status_code=422,
                detail=f"{restaurant.name} does not deliver to {address.city}.",
            )

    order.status = "PLACED"
    record_event(db, order)

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if cart:
        for item in cart.items:
            db.delete(item)

    db.commit()

    return {
        "message": "Order placed successfully",
        "confirmation_id": order.confirmation_id,
        "status": order.status,
        "total": order.total,
        "items": [
            {
                "dish_name": item.dish_name,
                "price": item.price,
                "quantity": item.quantity,
            }
            for item in order.items
        ],
        "delivery_address": order.delivery_address_snapshot
    }


# --------------------------------------------------
# 7. TRACK ORDER (AUTHENTICATED)
# --------------------------------------------------

@router.get("/delivery/availability")
def delivery_availability(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Can the restaurants in the cart deliver to this address, and how soon?"""
    address = db.query(DeliveryAddress).filter(
        DeliveryAddress.id == address_id, DeliveryAddress.user_id == current_user.id
    ).first()
    if not address:
        raise HTTPException(404, "Delivery address not found")
    dishes = [item.dish for item in get_or_create_cart(db, current_user.id).items if item.dish]
    results = []
    for restaurant in {d.restaurant.id: d.restaurant for d in dishes}.values():
        if is_located(restaurant):
            results.append(check_distance(restaurant, address))
            continue
        try:
            validate_delivery_coverage(address, db)
            minutes = restaurant.avg_prep_minutes + round(restaurant.distance_km * 3)
            results.append({"restaurant": restaurant.name, "available": True,
                            "distance_km": None, "eta_minutes": minutes, "detail": "Delivery available."})
        except HTTPException as error:
            results.append({"restaurant": restaurant.name, "available": False,
                            "distance_km": None, "eta_minutes": None, "detail": error.detail})
    return {"available": all(r["available"] for r in results), "restaurants": results}


@router.get("/orders/history")
def get_order_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    orders = db.query(Order).filter(
        Order.user_id == current_user.id
    ).order_by(Order.created_at.desc()).all()

    return {
        "count": len(orders),
        "orders": [
            {
                "confirmation_id": order.confirmation_id,
                "status": order.status,
                "total": order.total,
                "created_at": order.created_at,
                "delivery_address": order.delivery_address_snapshot,
                "items": [
                    {
                        "dish_id": item.dish_id,
                        "dish_name": item.dish_name,
                        "price": item.price,
                        "quantity": item.quantity
                    }
                    for item in order.items
                ]
            }
            for order in orders
        ]
    }

@router.get("/orders/{confirmation_id}")
def track_order(
    confirmation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.confirmation_id == confirmation_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    return {
        "confirmation_id": order.confirmation_id,
        "status": order.status,
        "total": order.total,
        "delivery_address": order.delivery_address_snapshot,
        "items": [
            {
                "name": item.dish_name,
                "quantity": item.quantity,
                "price": item.price
            }
            for item in order.items
        ]
    }


# --------------------------------------------------
# 8. CANCEL ORDER (AUTHENTICATED)
# --------------------------------------------------

@router.post("/orders/{confirmation_id}/cancel")
def cancel_order(
    confirmation_id: str,
    request: CancelOrderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(Order).filter(
        Order.confirmation_id == confirmation_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(404, "Order not found")

    if order.status not in CANCELLABLE:
        raise HTTPException(
            400,
            "This order cannot be cancelled"
        )

    order.status = "CANCELLED"
    record_event(db, order)
    db.commit()

    return {
        "message": "Order cancelled",
        "confirmation_id": confirmation_id,
        "reason": request.reason,
        "status": order.status
    }


# --------------------------------------------------
# 9. CREATE DELIVERY ADDRESS (AUTHENTICATED)
# --------------------------------------------------

@router.post(
    "/addresses",
    response_model=DeliveryAddressResponse,
    status_code=201
)
def create_delivery_address(
    request: DeliveryAddressCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    address_count = db.query(DeliveryAddress).filter(
        DeliveryAddress.user_id == current_user.id
    ).count()

    make_default = request.is_default or address_count == 0

    if make_default:
        db.query(DeliveryAddress).filter(
            DeliveryAddress.user_id == current_user.id
        ).update(
            {"is_default": False},
            synchronize_session=False
        )

    address_data = request.model_dump()
    address_data["is_default"] = make_default

    address = DeliveryAddress(
        user_id=current_user.id,
        **address_data
    )

    db.add(address)
    db.commit()
    db.refresh(address)

    return address


# --------------------------------------------------
# 10. GET ALL DELIVERY ADDRESSES (AUTHENTICATED)
# --------------------------------------------------

@router.get(
    "/addresses",
    response_model=list[DeliveryAddressResponse]
)
def get_delivery_addresses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return db.query(DeliveryAddress).filter(
        DeliveryAddress.user_id == current_user.id
    ).order_by(
        DeliveryAddress.is_default.desc(),
        DeliveryAddress.id.desc()
    ).all()


# --------------------------------------------------
# 11. GET ONE DELIVERY ADDRESS (AUTHENTICATED)
# --------------------------------------------------

@router.get(
    "/addresses/{address_id}",
    response_model=DeliveryAddressResponse
)
def get_delivery_address(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    address = db.query(DeliveryAddress).filter(
        DeliveryAddress.id == address_id,
        DeliveryAddress.user_id == current_user.id
    ).first()

    if not address:
        raise HTTPException(
            404,
            "Delivery address not found"
        )

    return address


# --------------------------------------------------
# 12. UPDATE DELIVERY ADDRESS (AUTHENTICATED)
# --------------------------------------------------

@router.put(
    "/addresses/{address_id}",
    response_model=DeliveryAddressResponse
)
def update_delivery_address(
    address_id: int,
    request: DeliveryAddressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    address = db.query(DeliveryAddress).filter(
        DeliveryAddress.id == address_id,
        DeliveryAddress.user_id == current_user.id
    ).first()

    if not address:
        raise HTTPException(
            404,
            "Delivery address not found"
        )

    updates = request.model_dump(exclude_unset=True)

    if updates.get("is_default") is True:
        db.query(DeliveryAddress).filter(
            DeliveryAddress.user_id == current_user.id
        ).update(
            {"is_default": False},
            synchronize_session=False
        )

    for field, value in updates.items():
        setattr(address, field, value)

    db.commit()
    db.refresh(address)

    return address


# --------------------------------------------------
# 13. DELETE DELIVERY ADDRESS (AUTHENTICATED)
# --------------------------------------------------

@router.delete("/addresses/{address_id}")
def delete_delivery_address(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    address = db.query(DeliveryAddress).filter(
        DeliveryAddress.id == address_id,
        DeliveryAddress.user_id == current_user.id
    ).first()

    if not address:
        raise HTTPException(
            404,
            "Delivery address not found"
        )

    was_default = address.is_default

    db.delete(address)
    db.commit()

    if was_default:
        replacement = db.query(DeliveryAddress).filter(
            DeliveryAddress.user_id == current_user.id
        ).order_by(
            DeliveryAddress.id.asc()
        ).first()

        if replacement:
            replacement.is_default = True
            db.commit()

    return {
        "message": "Delivery address deleted successfully",
        "address_id": address_id
    }


# --------------------------------------------------
# 14. SET DEFAULT DELIVERY ADDRESS (AUTHENTICATED)
# --------------------------------------------------

@router.post(
    "/addresses/{address_id}/default",
    response_model=DeliveryAddressResponse
)
def set_default_delivery_address(
    address_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    address = db.query(DeliveryAddress).filter(
        DeliveryAddress.id == address_id,
        DeliveryAddress.user_id == current_user.id
    ).first()

    if not address:
        raise HTTPException(
            404,
            "Delivery address not found"
        )

    db.query(DeliveryAddress).filter(
        DeliveryAddress.user_id == current_user.id
    ).update(
        {"is_default": False},
        synchronize_session=False
    )

    address.is_default = True

    db.commit()
    db.refresh(address)

    return address


# --------------------------------------------------
# 15. DISCOVER DISHES BY CITY AND CUISINE
# --------------------------------------------------

@router.get("/dishes/discover")
def discover_dishes(
    city: str = "",
    cuisine: str = "",
    search: str = "",
    veg: bool | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    limit: int = 30,
    offset: int = 0,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user)
):
    """
    Discover individual dishes based on the selected city
    and cuisine.

    Supported cuisines:
    North Indian, South Indian, Chinese, Pizza,
    Biryani, Healthy, Desserts.

    An empty cuisine returns dishes from all cuisines.
    """

    city = city or (user.city if user else "Hyderabad")

    if not city.strip():
        raise HTTPException(
            status_code=400,
            detail="City cannot be empty"
        )

    if min_price is not None and min_price < 0:
        raise HTTPException(
            status_code=400,
            detail="Minimum price cannot be negative"
        )

    if max_price is not None and max_price < 0:
        raise HTTPException(
            status_code=400,
            detail="Maximum price cannot be negative"
        )

    if (
        min_price is not None
        and max_price is not None
        and min_price > max_price
    ):
        raise HTTPException(
            status_code=400,
            detail="Minimum price cannot exceed maximum price"
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100"
        )

    if offset < 0:
        raise HTTPException(
            status_code=400,
            detail="Offset cannot be negative"
        )

    query = (
        db.query(Dish, Restaurant)
        .join(
            Restaurant,
            Dish.restaurant_id == Restaurant.id
        )
        .filter(
            Restaurant.city.ilike(city.strip()),
            Restaurant.is_open.is_(True),
            Restaurant.accepts_orders.is_(True),
            Dish.available.is_(True)
        )
    )

    # Filter by dish cuisine, not restaurant cuisine.
    if cuisine.strip() and cuisine.strip().lower() != "all":
        query = query.filter(
            Dish.cuisine.ilike(cuisine.strip())
        )

    # Search dish names and descriptions.
    if search.strip():
        search_term = f"%{search.strip()}%"

        query = query.filter(
            Dish.name.ilike(search_term)
            | Dish.description.ilike(search_term)
        )

    # Vegetarian / non-vegetarian filter.
    if veg is not None:
        query = query.filter(Dish.is_veg.is_(veg))

    # The signed-in customer's saved preference always applies.
    if user and user.diet in ("veg", "jain"):
        query = query.filter(Dish.is_veg.is_(True))
    if user and user.diet == "jain":
        query = query.filter(Dish.is_jain_friendly.is_(True))

    # Price filters.
    if min_price is not None:
        query = query.filter(Dish.price >= min_price)

    if max_price is not None:
        query = query.filter(Dish.price <= max_price)

    total = query.count()

    results = (
        query
        .order_by(
            Restaurant.rating.desc(),
            Dish.name.asc()
        )
        .offset(offset)
        .limit(limit)
        .all()
    )

    dishes = []

    for dish, restaurant in results:
        dishes.append({
            "id": dish.id,
            "restaurant_id": restaurant.id,
            "name": dish.name,
            "description": dish.description,
            "price": dish.price,
            "is_veg": dish.is_veg,
            "is_jain_friendly": dish.is_jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens,
            "prep_time_minutes": dish.prep_time_minutes,
            "available": dish.available,
            "category": dish.category,
            "cuisine": dish.cuisine,
            "image_url": dish.image_url,
            "ingredients": dish.ingredients,
            "portion_size": dish.portion_size,
            "calories": dish.calories,
            "protein_g": dish.protein_g,
            "carbs_g": dish.carbs_g,
            "fat_g": dish.fat_g,
            "customization_options": dish.customization_options,
            "add_ons": dish.add_ons,
            "restaurant": {
                "id": restaurant.id,
                "name": restaurant.name,
                "city": restaurant.city,
                "cuisine": restaurant.cuisine,
                "rating": restaurant.rating,
                "delivery_fee": restaurant.delivery_fee,
                "avg_prep_minutes": restaurant.avg_prep_minutes,
                "image_url": restaurant.image_url
            }
        })

    return {
        "city": city,
        "selected_cuisine": cuisine or "All",
        "count": len(dishes),
        "total": total,
        "limit": limit,
        "offset": offset,
        "dishes": dishes
    }

