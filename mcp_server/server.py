
import os
import requests

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# Load configuration from the project's root .env file.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

API_BASE_URL = os.getenv(
    "TWIGGY_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

mcp = FastMCP("Twiggy Food Ordering MCP Server")


def call_backend(method, endpoint, params=None, payload=None):
    """Send a request to the existing Twiggy FastAPI backend."""

    url = f"{API_BASE_URL}{endpoint}"

    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=payload,
            timeout=20
        )

        try:
            data = response.json()
        except ValueError:
            data = {"message": response.text}

        if not response.ok:
            return {
                "success": False,
                "status_code": response.status_code,
                "error": data
            }

        return {
            "success": True,
            "data": data
        }

    except requests.RequestException as error:
        return {
            "success": False,
            "error": str(error),
            "message": "Could not connect to the Twiggy backend. Check that FastAPI is running."
        }


# =========================================================
# TOOL 1: SEARCH RESTAURANTS
# =========================================================

@mcp.tool()
def search_restaurants(
    city: str = "Hyderabad",
    cuisine: str = "",
    veg: bool = False,
    max_price: float = 0,
    min_rating: float = 0
) -> dict:
    """
    Search available Twiggy restaurants.

    Supports city, cuisine, vegetarian preference,
    maximum dish price and minimum restaurant rating.
    """

    params = {"city": city}

    if cuisine:
        params["cuisine"] = cuisine

    if veg:
        params["veg"] = True

    if max_price > 0:
        params["max_price"] = max_price

    if min_rating > 0:
        params["min_rating"] = min_rating

    return call_backend(
        "GET",
        "/api/restaurants",
        params=params
    )


# =========================================================
# TOOL 2: GET RESTAURANT MENU
# =========================================================

@mcp.tool()
def get_menu(restaurant_id: int) -> dict:
    """
    Get the menu and available dishes for a restaurant.
    """

    return call_backend(
        "GET",
        f"/api/restaurants/{restaurant_id}/menu"
    )


# =========================================================
# TOOL 3: ADD ITEM TO CART
# =========================================================

@mcp.tool()
def add_to_cart(
    dish_id: int,
    quantity: int = 1,
    user_id: str = "demo-user"
) -> dict:
    """
    Add a dish to the user's Twiggy shopping cart.
    """

    if quantity < 1:
        return {
            "success": False,
            "error": "Quantity must be at least 1."
        }

    payload = {
        "user_id": user_id,
        "dish_id": dish_id,
        "quantity": quantity
    }

    return call_backend(
        "POST",
        "/api/cart/items",
        payload=payload
    )


# =========================================================
# TOOL 4: VIEW CART
# =========================================================

@mcp.tool()
def view_cart(user_id: str = "demo-user") -> dict:
    """
    View the user's cart, including items and total price.
    """

    return call_backend(
        "GET",
        "/api/cart",
        params={"user_id": user_id}
    )


# =========================================================
# TOOL 5: PREVIEW ORDER
# =========================================================

@mcp.tool()
def preview_order(user_id: str = "demo-user") -> dict:
    """
    Create an order preview.

    This does not place the order. The user must review
    the preview and explicitly confirm before placement.
    """

    return call_backend(
        "POST",
        "/api/orders/preview",
        payload={"user_id": user_id}
    )


# =========================================================
# TOOL 6: PLACE ORDER
# =========================================================

@mcp.tool()
def place_order(
    confirmation_id: str,
    user_id: str = "demo-user"
) -> dict:
    """
    Place an order using its preview confirmation ID.

    IMPORTANT: Call this only after the user has reviewed
    the preview and explicitly confirmed the purchase.
    Never treat a request to preview an order as permission
    to place it.
    """

    if not confirmation_id.strip():
        return {
            "success": False,
            "error": "A valid confirmation ID is required."
        }

    payload = {
        "user_id": user_id,
        "confirmation_id": confirmation_id
    }

    return call_backend(
        "POST",
        "/api/orders/place",
        payload=payload
    )


# =========================================================
# TOOL 7: TRACK ORDER
# =========================================================

@mcp.tool()
def track_order(
    confirmation_id: str,
    user_id: str = "demo-user"
) -> dict:
    """
    Get the status and details of an existing order.
    """

    return call_backend(
        "GET",
        f"/api/orders/{confirmation_id}",
        params={"user_id": user_id}
    )


# =========================================================
# TOOL 8: CANCEL ORDER
# =========================================================

@mcp.tool()
def cancel_order(
    confirmation_id: str,
    user_id: str = "demo-user"
) -> dict:
    """
    Request cancellation of an existing order.

    The backend checks whether the order can be cancelled.
    """

    return call_backend(
        "POST",
        f"/api/orders/{confirmation_id}/cancel",
        payload={"user_id": user_id}
    )


# =========================================================
# START MCP SERVER
# =========================================================

if __name__ == "__main__":
    mcp.run(transport="stdio")