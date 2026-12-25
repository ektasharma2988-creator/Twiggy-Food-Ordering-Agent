
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.api.auth_routes import get_current_user

from backend.app.models.entities import (
    User,
    DeliveryAddress,
    Restaurant,
    Dish,
    Cart,
    CartItem,
    Order,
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
        "delivery_instructions": (
            address.delivery_instructions or ""
        )
    }


# --------------------------------------------------
# 1. SEARCH RESTAURANTS (PUBLIC)
# --------------------------------------------------

@router.get("/restaurants")
def search_restaurants(
    city: str = "Hyderabad",
    cuisine: str = "",
    veg: bool | None = None,
    max_price: float | None = None,
    min_rating: float = 0,
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant).filter(
        Restaurant.city.ilike(f"%{city}%")
    )

    if cuisine:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    query = query.filter(
        Restaurant.rating >= min_rating,
        Restaurant.is_open == True,
        Restaurant.accepts_orders == True
    )

    if veg is not None or max_price is not None:
        query = query.filter(
            Restaurant.dishes.any(Dish.available == True)
        )

    restaurants = query.all()
    results = []

    for restaurant in restaurants:
        dishes = [
            dish for dish in restaurant.dishes
            if dish.available
        ]

        if veg is not None:
            dishes = [
                dish for dish in dishes
                if dish.is_veg == veg
            ]

        if max_price is not None:
            dishes = [
                dish for dish in dishes
                if dish.price <= max_price
            ]

        if (veg is not None or max_price is not None) and not dishes:
            continue

        eta = (
            restaurant.avg_prep_minutes
            + round(restaurant.distance_km * 3)
        )

        results.append({
            "id": restaurant.id,
            "name": restaurant.name,
            "cuisine": restaurant.cuisine,
            "city": restaurant.city,
            "address": restaurant.address,
            "rating": restaurant.rating,
            "eta_minutes": eta,
            "distance_km": restaurant.distance_km,
            "is_open": restaurant.is_open
        })

    return {
        "count": len(results),
        "restaurants": results
    }


# --------------------------------------------------
# 2. GET RESTAURANT MENU (PUBLIC)
# --------------------------------------------------

@router.get("/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: int,
    db: Session = Depends(get_db)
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

    if user.diet == "nonveg" and dish.is_veg:
        raise HTTPException(
            400,
            "This dish does not match your non-vegetarian preference"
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
            "price": item.dish.price,
            "quantity": item.quantity,
            "subtotal": subtotal
        })

    return {
        "user_id": current_user.id,
        "items": items,
        "total": round(total, 2)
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

        if user.diet == "nonveg" and dish.is_veg:
            raise HTTPException(
                400,
                "Non-vegetarian preference violated"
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

        subtotal = dish.price * item.quantity
        total += subtotal

        order_items.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "price": dish.price,
            "quantity": item.quantity
        })

    if total > 2000:
        return {
            "requires_additional_confirmation": True,
            "message": (
                "Your order exceeds Rs 2,000. "
                "Please review and confirm the higher amount."
            ),
            "total": round(total, 2),
            "delivery_address": address_snapshot
        }

    confirmation_id = str(uuid4())

    order = Order(
        user_id=user.id,
        confirmation_id=confirmation_id,
        status="PREVIEWED",
        total=round(total, 2),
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

    db.commit()

    return {
        "message": "Order preview created. Confirmation required.",
        "confirmation_id": confirmation_id,
        "expires_in_minutes": 10,
        "items": order_items,
        "total": round(total, 2),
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

    if order.status != "PREVIEWED":
        raise HTTPException(
            400,
            "Order is not awaiting confirmation"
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

    order.status = "PLACED"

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
        "delivery_address": order.delivery_address_snapshot
    }


# --------------------------------------------------
# 7. TRACK ORDER (AUTHENTICATED)
# --------------------------------------------------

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

    if order.status not in ["PLACED", "PREPARING"]:
        raise HTTPException(
            400,
            "This order cannot be cancelled"
        )

    order.status = "CANCELLED"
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
