from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.auth_routes import get_current_user
from backend.app.core import geocoding
from backend.app.core.database import get_db
from backend.app.models.entities import SavedLocation, User

router = APIRouter(prefix="/api", tags=["Location"])

FIELDS = ("label", "locality", "city", "state", "postal_code", "latitude", "longitude")


class LocationIn(BaseModel):
    label: str = Field(min_length=1, max_length=300)
    locality: str = Field(default="", max_length=150)
    city: str = Field(default="", max_length=100)
    state: str = Field(default="", max_length=100)
    postal_code: str = Field(default="", max_length=10)
    latitude: float = Field(ge=6, le=38)
    longitude: float = Field(ge=68, le=98)


@router.get("/locations/search")
def search_locations(q: str = Query(min_length=3, max_length=100)):
    try:
        return {"places": list(geocoding.search_places(" ".join(q.split()).lower()))}
    except (OSError, ValueError):
        raise HTTPException(503, "Location search is unavailable. Please try again.")


@router.get("/locations/reverse")
def reverse_location(lat: float = Query(ge=6, le=38), lng: float = Query(ge=68, le=98)):
    try:
        place = geocoding.reverse_place(round(lat, 4), round(lng, 4))
    except (OSError, ValueError):
        raise HTTPException(503, "Could not look up this location. Please search for it instead.")
    if not place:
        raise HTTPException(404, "No Indian address found here. Please search for it instead.")
    return place


@router.get("/me/location")
def get_saved_location(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    saved = db.get(SavedLocation, user.id)
    return {"location": {field: getattr(saved, field) for field in FIELDS} if saved else None}


@router.delete("/me/location")
def clear_location(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    saved = db.get(SavedLocation, user.id)
    if saved:
        db.delete(saved)
        db.commit()
    return {"location": None}


@router.put("/me/location")
def save_location(
    payload: LocationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    saved = db.get(SavedLocation, user.id) or SavedLocation(user_id=user.id)
    for field in FIELDS:
        setattr(saved, field, getattr(payload, field))
    db.add(saved)
    db.commit()
    return {"location": payload.model_dump()}
