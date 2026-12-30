from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.auth_routes import get_current_user
from backend.app.core import geocoding
from backend.app.core.database import get_db
from backend.app.core.location import FIELDS, serving_city, store_location
from backend.app.models.entities import SavedLocation, User
from backend.app.schemas.location import LocationIn

router = APIRouter(prefix="/api", tags=["Location"])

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
    if not saved:
        return {"location": None, "city": None}
    return {"location": {field: getattr(saved, field) for field in FIELDS}, "city": serving_city(saved)}


@router.put("/me/location")
def save_location(
    payload: LocationIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    store_location(db, user, payload)
    db.commit()
    return {"location": payload.model_dump(), "city": user.city}
