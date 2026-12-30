import os
from pathlib import Path

import requests
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

from backend.app.api.auth_routes import get_optional_user
from backend.app.core.cities import city_mentioned, normalize_city
from backend.app.core.diet import dish_allowed

# Load environment variables
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")
# Genie calls this same app, so default to the port it is running on.
API_BASE_URL = (
    os.getenv("TWIGGY_API_URL")
    or "https://twiggy-backend-koxm.onrender.com"
).strip().rstrip("/")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# Without a key the rest of Twiggy still runs; only Genie is switched off.
client = genai.Client(api_key=API_KEY) if API_KEY else None


def require_client():
    if client is None:
        raise HTTPException(
            status_code=503,
            detail="Genie is not set up yet. Add GEMINI_API_KEY on the server.",
        )
    return client

router = APIRouter(prefix="/genie", tags=["Genie AI"])


@router.post("/stt")
async def speech_to_text(audio: UploadFile = File(...)):
    if audio.content_type not in {
        "audio/webm",
        "audio/webm;codecs=opus",
        "audio/mp4",
        "audio/mpeg",
        "audio/wav",
        "audio/x-wav",
    }:
        raise HTTPException(status_code=415, detail="Unsupported audio format")

    gemini = require_client()
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="No audio data received")
    if len(audio_bytes) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio exceeds 15 MB")

    try:
        response = gemini.models.generate_content(
            model=MODEL,
            contents=[
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type=audio.content_type.split(";")[0],
                ),
                "Transcribe the spoken audio exactly. Return only the transcript; "
                "if there is no speech, return an empty string.",
            ],
        )
        transcript = (response.text or "").strip()
        return {"transcript": transcript}
    except Exception as error:
        print("Genie speech-to-text error:", error)
        raise HTTPException(
            status_code=502,
            detail="Speech-to-text could not process the audio.",
        )


class ChatRequest(BaseModel):
    message: str
    # The place the customer is browsing from, if they picked one.
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    radius_km: float = Field(default=5, gt=0, le=10)
    place: str = Field(default="", max_length=300)


class ChatResponse(BaseModel):
    reply: str
    city: str


DEFAULT_CITY = "Hyderabad"


def chat_city(message, user):
    """A city named in the message wins, then the customer's saved city."""
    saved = (normalize_city(user.city) or user.city) if user else None
    return city_mentioned(message) or saved or DEFAULT_CITY


SYSTEM_INSTRUCTION = """
You are Genie, the AI food ordering assistant for Twiggy.

You help users discover restaurants, explore menus,
understand food prices and use Twiggy's ordering features.

IMPORTANT DATA RULES:

1. Use only restaurant and menu data provided in the context.
2. Never invent restaurant names, dishes, prices, ratings,
   delivery times or availability.
3. Recommend only restaurants present in the supplied data.
4. Always respect the requested city. Never offer restaurants
   from a different city.
5. If the requested city has no restaurants in the data, say
   Twiggy has no restaurant data for that city.
6. Respect cuisine preferences such as North Indian, South Indian
   or Chinese, using the menu data.
7. Respect vegetarian, non-vegetarian, Jain and allergen
   preferences using the dish attributes.
8. Respect the user's budget. Do not recommend dishes that
   cost more than it.
9. Never claim an item has been added to the cart unless the
   backend confirms it.
10. Never claim an order has been placed unless the backend
    confirms it.
11. Never place or cancel an order without explicit user
    confirmation.
12. If information is missing, say that it is unavailable.
13. Be friendly, concise and helpful.
"""


def get_twiggy_data(city, near=None):
    """Fetch real restaurants and their menus from Twiggy."""

    try:
        restaurant_response = requests.get(
            f"{API_BASE_URL}/api/restaurants",
            params=near or {
                "city": city,
                "min_rating": 0
            },
            timeout=20
        )

        restaurant_response.raise_for_status()

        restaurant_data = restaurant_response.json()
        restaurants = restaurant_data.get("restaurants", [])

        for restaurant in restaurants:
            restaurant_id = restaurant["id"]

            menu_response = requests.get(
                f"{API_BASE_URL}/api/restaurants/{restaurant_id}/menu",
                timeout=20
            )

            menu_response.raise_for_status()

            restaurant["menu_details"] = menu_response.json()

        return {
            "count": len(restaurants),
            "restaurants": restaurants
        }

    except requests.RequestException as error:
        print("Twiggy backend connection error:", error)

        raise HTTPException(
            status_code=503,
            detail="Twiggy backend is unavailable. Please try again."
        )

    except (ValueError, KeyError) as error:
        print("Twiggy data error:", error)

        raise HTTPException(
            status_code=502,
            detail="Could not read restaurant data from Twiggy."
        )


DIET_LABELS = {
    "veg": "Vegetarian",
    "nonveg": "Non-Vegetarian",
    "jain": "Jain",
    "none": "No Preference",
}


def apply_preferences(data, user):
    """Remove dishes the customer must not be offered, before Gemini sees them."""
    if user is None:
        return data
    avoid = set(user.allergens or [])
    restaurants = []
    for restaurant in data["restaurants"]:
        menu = [
            dish for dish in restaurant["menu_details"]["menu"]
            if dish_allowed(user.diet, dish["is_veg"], dish["is_jain_friendly"])
            and not avoid & set(dish["allergens"] or [])
        ]
        if menu:
            restaurants.append(
                {**restaurant, "menu_details": {**restaurant["menu_details"], "menu": menu}}
            )
    return {"count": len(restaurants), "restaurants": restaurants}


def compact_context(data):
    """One line per dish. The raw records are several times larger."""
    lines = []
    for restaurant in data["restaurants"]:
        lines.append(
            f"\n{restaurant['name']} (restaurant id {restaurant['id']}, "
            f"{restaurant['city']}, {restaurant['cuisine']}, "
            f"rating {restaurant['rating']}, {restaurant['eta_minutes']} min)"
        )
        for dish in restaurant["menu_details"]["menu"]:
            if not dish["available"]:
                continue
            diet = "veg" if dish["is_veg"] else "non-veg"
            if dish["is_jain_friendly"]:
                diet += ", jain"
            allergens = ", ".join(dish["allergens"] or []) or "none listed"
            lines.append(
                f"- {dish['name']} | Rs {dish['price']:g} | {diet} | "
                f"{dish['cuisine']} | allergens: {allergens}"
            )
    return "\n".join(lines)


# Serve Genie website
@router.get("/ui", include_in_schema=False)
def genie_home():

    html_file = Path(__file__).parent / "templates" / "index.html"

    if not html_file.exists():
        raise HTTPException(
            status_code=404,
            detail="Genie website file not found."
        )

    return FileResponse(html_file)


# Genie AI chat endpoint
@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, user=Depends(get_optional_user)):

    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Please enter a message.")

    gemini = require_client()

    # Step 1: Fetch actual Twiggy database records
    city = chat_city(request.message, user)
    near = None
    # A city named in the message wins over the picked location.
    if request.lat is not None and request.lng is not None and not city_mentioned(request.message):
        near = {"lat": request.lat, "lng": request.lng, "radius_km": request.radius_km}
        city = f"within {request.radius_km:g} km of {request.place or 'your location'}"
    twiggy_data = apply_preferences(get_twiggy_data(city, near), user)

    # Step 2: Prepare real database context
    database_context = compact_context(twiggy_data)

    # Step 3: Ask Gemini to answer using this context
    try:
        response = gemini.models.generate_content(
            model=MODEL,
            contents=(
                SYSTEM_INSTRUCTION
                + f"\n\nThe data below is for {city}. Say which city you searched."
                + (
                    f"\nThe customer's saved food preference is {DIET_LABELS.get(user.diet, user.diet)}. "
                    "Dishes that break it, or contain their listed allergens, have been removed. "
                    "Never suggest a dish that is not in the data."
                    if user else ""
                )
                + "\n\nREAL TWIGGY DATABASE DATA:\n"
                + database_context
                + "\n\nUSER MESSAGE:\n"
                + request.message
            )
        )

        return ChatResponse(
            city=city,
            reply=response.text or "Sorry, I could not generate a response."
        )

    except Exception as error:
        print("Genie AI error:", error)

        raise HTTPException(
            status_code=500,
            detail="Genie AI could not process your request."
        )
