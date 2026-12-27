
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types


# --------------------------------------------------
# 1. ENVIRONMENT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

API_BASE_URL = os.getenv(
    "TWIGGY_API_URL",
    "http://127.0.0.1:8012"
).strip().rstrip("/")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing from .env")

client = genai.Client(api_key=API_KEY)

router = APIRouter(prefix="/genie", tags=["Genie AI"])


# --------------------------------------------------
# 2. CITY DETECTION
# --------------------------------------------------

CITY_ALIASES = {
    "Mumbai": ["mumbai", "bombay"],
    "Hyderabad": ["hyderabad"],
    "Delhi": ["delhi", "new delhi"],
    "Bengaluru": ["bengaluru", "bangalore"],
    "Chennai": ["chennai", "madras"],
    "Kolkata": ["kolkata", "calcutta"],
    "Pune": ["pune"],
    "Ahmedabad": ["ahmedabad"],
    "Jaipur": ["jaipur"],
    "Lucknow": ["lucknow"],
    "Surat": ["surat"],
    "Nagpur": ["nagpur"],
    "Indore": ["indore"],
    "Bhopal": ["bhopal"],
    "Chandigarh": ["chandigarh"],
    "Kochi": ["kochi", "cochin"],
    "Thiruvananthapuram": [
        "thiruvananthapuram",
        "trivandrum"
    ],
    "Visakhapatnam": [
        "visakhapatnam",
        "vizag"
    ],
    "Vijayawada": ["vijayawada"],
    "Nizamabad": ["nizamabad"],
    "Warangal": ["warangal"],
    "Gurugram": ["gurugram", "gurgaon"],
    "Noida": ["noida"],
    "Patna": ["patna"],
    "Ranchi": ["ranchi"],
    "Raipur": ["raipur"],
    "Dehradun": ["dehradun"],
    "Mysuru": ["mysuru", "mysore"],
    "Coimbatore": ["coimbatore"],
    "Mangalore": ["mangalore", "mangaluru"],
    "Amritsar": ["amritsar"],
    "Jodhpur": ["jodhpur"],
    "Udaipur": ["udaipur"],
    "Vadodara": ["vadodara", "baroda"],
    "Nashik": ["nashik"],
    "Aurangabad": ["aurangabad", "chhatrapati sambhajinagar"],
    "Guwahati": ["guwahati"],
    "Srinagar": ["srinagar"],
    "Jammu": ["jammu"],
    "Agra": ["agra"],
    "Varanasi": ["varanasi", "banaras"],
}


def detect_city(message: str) -> str:
    """
    Detect a supported Indian city name from a user message.

    Hyderabad remains the default when no city is mentioned,
    preserving Twiggy's existing behaviour.
    """

    normalized_message = message.lower()

    matches = []

    for city, aliases in CITY_ALIASES.items():
        for alias in aliases:
            pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"

            match = re.search(pattern, normalized_message)

            if match:
                matches.append(
                    (match.start(), -len(alias), city)
                )

    if not matches:
        return "Hyderabad"

    # Select the earliest and most specific matching city.
    matches.sort()

    return matches[0][2]


# --------------------------------------------------
# 3. SPEECH TO TEXT
# --------------------------------------------------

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
        raise HTTPException(
            status_code=415,
            detail="Unsupported audio format"
        )

    audio_bytes = await audio.read()

    if not audio_bytes:
        raise HTTPException(
            status_code=400,
            detail="No audio data received"
        )

    if len(audio_bytes) > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Audio exceeds 15 MB"
        )

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                types.Part.from_bytes(
                    data=audio_bytes,
                    mime_type=audio.content_type.split(";")[0],
                ),
                (
                    "Transcribe the spoken audio exactly. "
                    "Return only the transcript. "
                    "If there is no speech, return an empty string."
                ),
            ],
        )

        transcript = (response.text or "").strip()

        return {"transcript": transcript}

    except Exception as error:
        print("Genie speech-to-text error:", error)

        raise HTTPException(
            status_code=502,
            detail="Speech-to-text could not process the audio."
        )


# --------------------------------------------------
# 4. REQUEST AND RESPONSE MODELS
# --------------------------------------------------

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


# --------------------------------------------------
# 5. GENIE SYSTEM INSTRUCTIONS
# --------------------------------------------------

SYSTEM_INSTRUCTION = """
You are Genie, the AI food ordering assistant for Twiggy.

You help users discover restaurants, explore menus,
understand food prices and use Twiggy's ordering features.

IMPORTANT DATA RULES:

1. Use only restaurant and menu data provided in the context.

2. Never invent restaurant names, dishes, prices, ratings,
   delivery times or availability.

3. Recommend only restaurants present in the supplied data.

4. Always respect the requested city.

5. NEVER recommend restaurants from Hyderabad when the
   user asks for Mumbai, or from another city.

6. If the requested city has zero restaurants in the database,
   clearly explain that restaurant data is not currently available
   for that city.

7. Do not replace an unsupported city with another city.

8. Respect cuisine preferences such as Chinese, Italian,
   North Indian, South Indian and other cuisines using
   the actual available menu data.

9. Respect vegetarian, non-vegetarian, Jain and allergen
   preferences using the actual dish attributes.

10. Respect the user's budget. Do not recommend dishes
    exceeding the requested budget.

11. Never claim that an item has been added to the cart
    unless the backend confirms it.

12. Never claim an order has been placed unless the backend
    confirms it.

13. Never place or cancel an order without explicit
    user confirmation.

14. If information is missing, clearly say that it is unavailable.

15. Be friendly, concise and helpful.

16. When no city is specified, use the city supplied
    in the database context.
"""


# --------------------------------------------------
# 6. FETCH RESTAURANTS AND MENUS
# --------------------------------------------------

def get_twiggy_data(city: str = "Hyderabad"):
    """
    Retrieve actual restaurants and their menus for the
    requested city from the Twiggy backend.
    """

    try:

        print(f"Genie requesting restaurants in: {city}")
        print(f"Twiggy backend URL: {API_BASE_URL}")

        restaurant_response = requests.get(
            f"{API_BASE_URL}/api/restaurants",
            params={
                "city": city,
                "min_rating": 0
            },
            timeout=20
        )

        restaurant_response.raise_for_status()

        restaurant_data = restaurant_response.json()

        restaurants = restaurant_data.get("restaurants", [])

        if not isinstance(restaurants, list):
            raise ValueError(
                "Restaurant API returned an unexpected response."
            )

        # Retrieve menus only for restaurants in the requested city.
        for restaurant in restaurants:

            restaurant_id = restaurant.get("id")

            if restaurant_id is None:
                continue

            menu_response = requests.get(
                (
                    f"{API_BASE_URL}/api/restaurants/"
                    f"{restaurant_id}/menu"
                ),
                timeout=20
            )

            menu_response.raise_for_status()

            restaurant["menu_details"] = menu_response.json()

        return {
            "requested_city": city,
            "count": len(restaurants),
            "restaurants": restaurants
        }

    except requests.RequestException as error:

        print("Twiggy backend connection error:", error)

        raise HTTPException(
            status_code=503,
            detail="Twiggy backend is unavailable. Please try again."
        )

    except (ValueError, KeyError, TypeError) as error:

        print("Twiggy data error:", error)

        raise HTTPException(
            status_code=502,
            detail="Could not read restaurant data from Twiggy."
        )


# --------------------------------------------------
# 7. GENIE WEBSITE
# --------------------------------------------------

@router.get("/ui", include_in_schema=False)
def genie_home():

    html_file = (
        Path(__file__).parent /
        "templates" /
        "index.html"
    )

    if not html_file.exists():

        raise HTTPException(
            status_code=404,
            detail="Genie website file not found."
        )

    return FileResponse(html_file)


# --------------------------------------------------
# 8. GENIE CHAT ENDPOINT
# --------------------------------------------------

@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    user_message = request.message.strip()

    if not user_message:

        raise HTTPException(
            status_code=400,
            detail="Please enter a message."
        )

    # STEP 1: Detect requested city.
    requested_city = detect_city(user_message)

    print(f"Genie detected city: {requested_city}")

    # STEP 2: Fetch actual restaurants and menus for that city.
    twiggy_data = get_twiggy_data(requested_city)

    # STEP 3: Prepare actual database context.
    database_context = str(twiggy_data)

    # STEP 4: Prepare the Gemini prompt.
    complete_prompt = (
        SYSTEM_INSTRUCTION
        + "\n\nREQUESTED CITY:\n"
        + requested_city
        + "\n\nREAL TWIGGY DATABASE DATA:\n"
        + database_context
        + "\n\nUSER MESSAGE:\n"
        + user_message
    )

    # STEP 5: Generate the response.
    try:

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=complete_prompt
        )

        reply = (
            response.text or
            "Sorry, I could not generate a response."
        )

        return ChatResponse(reply=reply)

    except Exception as error:

        print("Genie AI error:", error)

        raise HTTPException(
            status_code=500,
            detail="Genie AI could not process your request."
        )
