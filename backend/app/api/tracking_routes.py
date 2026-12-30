"""Order status history for customers, and status updates from restaurant staff.

Nothing here is simulated: a status changes only when staff change it.
"""
import hmac
import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.auth_routes import get_current_user
from backend.app.core.database import get_db
from backend.app.core.delivery import MINUTES_PER_KM, is_demo, is_located
from backend.app.core.geocoding import haversine_km
from backend.app.models.entities import Dish, Order, OrderEvent, OrderPartner, User

router = APIRouter(prefix="/api", tags=["Tracking"])

FLOW = [
    ("PLACED", "Order Placed"),
    ("ACCEPTED", "Accepted"),
    ("PREPARING", "Preparing"),
    ("READY", "Ready"),
    ("PARTNER_ASSIGNED", "Partner Assigned"),
    ("PICKED_UP", "Picked Up"),
    ("ON_THE_WAY", "On the Way"),
    ("DELIVERED", "Delivered"),
]
STATUSES = [status for status, _ in FLOW]
CANCELLABLE = ("PLACED", "ACCEPTED", "PREPARING")


def record_event(db: Session, order: Order):
    db.add(OrderEvent(order_id=order.id, status=order.status, created_at=datetime.now(timezone.utc)))


def _utc(value):
    return value.replace(tzinfo=timezone.utc) if value and value.tzinfo is None else value


def _restaurants(db, order):
    found = {}
    for item in order.items:
        dish = db.query(Dish).filter(Dish.id == item.dish_id).first()
        if dish:
            found[dish.restaurant.id] = dish.restaurant
    return list(found.values())


def _summary(db, order):
    events = db.query(OrderEvent).filter(OrderEvent.order_id == order.id).order_by(OrderEvent.id).all()
    times = {event.status: _utc(event.created_at) for event in events}
    partner = db.get(OrderPartner, order.id)
    steps = list(FLOW)
    if order.status == "CANCELLED":
        steps = [step for step in FLOW if step[0] in times] + [("CANCELLED", "Cancelled")]
    return {
        "confirmation_id": order.confirmation_id,
        "status": order.status,
        "total": order.total,
        "steps": [{"status": s, "label": label, "at": times.get(s)} for s, label in steps],
        "partner": {"name": partner.name, "phone": partner.phone} if partner else None,
        "items": [{"name": i.dish_name, "quantity": i.quantity, "price": i.price} for i in order.items],
    }


@router.get("/orders/{confirmation_id}/tracking")
def tracking(confirmation_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    order = db.query(Order).filter(
        Order.confirmation_id == confirmation_id, Order.user_id == user.id
    ).first()
    if not order or order.status in ("PREVIEWED", "EXPIRED"):
        raise HTTPException(404, "Order not found")

    result = _summary(db, order)
    address = order.delivery_address_snapshot or {}
    destination = None
    if address.get("latitude") is not None:
        destination = {"latitude": address["latitude"], "longitude": address["longitude"]}

    restaurants = _restaurants(db, order)
    minutes = []
    for restaurant in restaurants:
        distance = restaurant.distance_km or 0
        if destination and is_located(restaurant):
            distance = haversine_km(
                restaurant.latitude, restaurant.longitude,
                destination["latitude"], destination["longitude"],
            )
        minutes.append(restaurant.avg_prep_minutes + round(distance * MINUTES_PER_KM))

    placed = next((s["at"] for s in result["steps"] if s["status"] == "PLACED"), None)
    active = order.status not in ("DELIVERED", "CANCELLED")
    result.update(
        estimated_delivery_at=placed + timedelta(minutes=max(minutes)) if placed and minutes and active else None,
        restaurants=[
            {"name": r.name, "latitude": r.latitude, "longitude": r.longitude, "demo": is_demo(r)}
            for r in restaurants if is_located(r)
        ],
        destination=destination,
    )
    return result


def require_staff(x_staff_key: str = Header(default="")):
    key = os.getenv("STAFF_API_KEY", "")
    if len(key) < 16:
        raise HTTPException(503, "Staff updates are off. Set STAFF_API_KEY (16+ characters).")
    if not hmac.compare_digest(x_staff_key.encode(), key.encode()):
        raise HTTPException(401, "Wrong staff key")


class StatusUpdate(BaseModel):
    status: str
    partner_name: str = Field(default="", max_length=100)
    partner_phone: str = Field(default="", pattern=r"^([6-9][0-9]{9})?$")


@router.get("/staff/orders", dependencies=[Depends(require_staff)])
def staff_orders(db: Session = Depends(get_db)):
    orders = db.query(Order).filter(Order.status.in_(STATUSES[:-1])).order_by(Order.id.desc()).limit(100).all()
    result = []
    for order in orders:
        position = STATUSES.index(order.status)
        result.append({
            **_summary(db, order),
            "next_status": STATUSES[position + 1],
            "next_label": FLOW[position + 1][1],
            "restaurants": [r.name for r in _restaurants(db, order)],
            "delivery_address": order.delivery_address_snapshot,
        })
    return {"orders": result}


@router.post("/staff/orders/{confirmation_id}/status", dependencies=[Depends(require_staff)])
def update_status(confirmation_id: str, update: StatusUpdate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.confirmation_id == confirmation_id).with_for_update().first()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status not in STATUSES[:-1] or update.status != STATUSES[STATUSES.index(order.status) + 1]:
        raise HTTPException(409, f"Order is {order.status}; it can only move one step forward.")
    if update.status == "PARTNER_ASSIGNED":
        if not update.partner_name.strip() or not update.partner_phone:
            raise HTTPException(422, "Enter the delivery partner's name and 10-digit mobile number.")
        db.merge(OrderPartner(order_id=order.id, name=update.partner_name.strip(), phone=update.partner_phone))
    order.status = update.status
    record_event(db, order)
    db.commit()
    return _summary(db, order)
