
import os
import requests

from dotenv import load_dotenv
from mcp.server.fastmcp import Context, FastMCP

# Load configuration from the project's root .env file.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

API_BASE_URL = os.getenv(
    "TWIGGY_API_URL",
    "http://127.0.0.1:8012"
).rstrip("/")
ACCESS_TOKEN = os.getenv("TWIGGY_ACCESS_TOKEN", "")

# FastMCP only accepts localhost Host headers when its host is left at the
# default, which makes a deployed server answer 421. Pass the real bind host.
MCP_HOST = os.getenv("MCP_HOST", "127.0.0.1")
MCP_PORT = int(os.getenv("MCP_PORT") or os.getenv("PORT") or "8011")

mcp = FastMCP("Twiggy Food Ordering MCP Server", host=MCP_HOST, port=MCP_PORT)


def request_bearer(ctx: Context | None):
    if ctx is None:
        return ACCESS_TOKEN
    try:
        request = ctx.request_context.request
        if request is not None:
            authorization = request.headers.get("authorization", "")
            if authorization.lower().startswith("bearer "):
                return authorization[7:].strip()
    except (AttributeError, ValueError):
        pass
    return ACCESS_TOKEN


def call_backend(method, endpoint, params=None, payload=None, ctx: Context | None = None):
    """Send a request to the existing Twiggy FastAPI backend."""

    url = f"{API_BASE_URL}{endpoint}"

    try:
        headers = {}
        token = request_bearer(ctx)
        if token:
            headers["Authorization"] = f"Bearer {token}"

        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=payload,
            headers=headers,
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
    ctx: Context,
    city: str = "",
    cuisine: str = "",
    dish_cuisine: str = "",
    veg: bool = False,
    max_price: float = 0,
    min_rating: float = 0
) -> dict:
    """
    Search available Twiggy restaurants.

    Supports city, cuisine, vegetarian preference,
    maximum dish price and minimum restaurant rating.
    """

    # With no city, the backend uses the signed-in customer's own.
    params = {"city": city} if city else {}

    if cuisine:
        params["cuisine"] = cuisine

    if dish_cuisine:
        params["dish_cuisine"] = dish_cuisine

    if veg:
        params["veg"] = True

    if max_price > 0:
        params["max_price"] = max_price

    if min_rating > 0:
        params["min_rating"] = min_rating

    return call_backend(
        "GET",
        "/api/restaurants",
        params=params,
        ctx=ctx
    )


# =========================================================
# TOOL 2: GET RESTAURANT MENU
# =========================================================

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: int) -> dict:
    """
    Get the menu and available dishes for a restaurant.
    """

    return call_backend(
        "GET",
        f"/api/restaurants/{restaurant_id}/menu",
        ctx=ctx
    )


# =========================================================
# TOOL 3: ADD ITEM TO CART
# =========================================================

@mcp.tool()
def add_to_cart(
    ctx: Context,
    dish_id: int,
    quantity: int = 1
) -> dict:
    """
    Add a dish to the user's Twiggy shopping cart.
    """

    if quantity < 1:
        return {
            "success": False,
            "error": "Quantity must be at least 1."
        }

    payload = {"dish_id": dish_id, "quantity": quantity}

    return call_backend(
        "POST",
        "/api/cart/items",
        payload=payload,
        ctx=ctx
    )


# =========================================================
# TOOL 4: VIEW CART
# =========================================================

@mcp.tool()
def view_cart(ctx: Context) -> dict:
    """
    View the user's cart, including items and total price.
    """

    return call_backend("GET", "/api/cart", ctx=ctx)


# =========================================================
# TOOL 5: PREVIEW ORDER
# =========================================================

@mcp.tool()
def preview_order(ctx: Context, address_id: int) -> dict:
    """
    Create an order preview.

    This does not place the order. The user must review
    the preview and explicitly confirm before placement.
    """

    return call_backend(
        "POST",
        "/api/orders/preview",
        payload={"address_id": address_id},
        ctx=ctx
    )


# =========================================================
# TOOL 6: PLACE ORDER
# =========================================================

@mcp.tool()
def place_order(
    ctx: Context,
    confirmation_id: str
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

    payload = {"confirmation_id": confirmation_id}

    return call_backend(
        "POST",
        "/api/orders/place",
        payload=payload,
        ctx=ctx
    )


# =========================================================
# TOOL 7: TRACK ORDER
# =========================================================

@mcp.tool()
def track_order(
    ctx: Context,
    confirmation_id: str
) -> dict:
    """
    Get the status and details of an existing order.
    """

    return call_backend("GET", f"/api/orders/{confirmation_id}", ctx=ctx)


# =========================================================
# TOOL 8: CANCEL ORDER
# =========================================================

@mcp.tool()
def cancel_order(
    ctx: Context,
    confirmation_id: str,
    reason: str = "Customer requested cancellation"
) -> dict:
    """
    Request cancellation of an existing order.

    The backend checks whether the order can be cancelled.
    """

    return call_backend(
        "POST",
        f"/api/orders/{confirmation_id}/cancel",
        payload={"reason": reason},
        ctx=ctx
    )


# =========================================================
# START MCP SERVER
# =========================================================

if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    if transport == "streamable-http":
        import uvicorn

        async def authorized_mcp(scope, receive, send):
            if scope["type"] == "http":
                headers = {key.lower(): value for key, value in scope.get("headers", [])}
                authorization = headers.get(b"authorization", b"").decode("latin-1")
                if not authorization.lower().startswith("bearer "):
                    await send({
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [(b"content-type", b"application/json")],
                    })
                    await send({"type": "http.response.body", "body": b'{"detail":"Authentication required"}'})
                    return

                token = authorization[7:].strip()
                try:
                    profile = requests.get(
                        f"{API_BASE_URL}/api/auth/me",
                        headers={"Authorization": f"Bearer {token}"},
                        timeout=10,
                    )
                    if not profile.ok:
                        raise requests.RequestException("Invalid bearer token")
                except requests.RequestException:
                    await send({
                        "type": "http.response.start",
                        "status": 401,
                        "headers": [(b"content-type", b"application/json")],
                    })
                    await send({"type": "http.response.body", "body": b'{"detail":"Invalid bearer token"}'})
                    return

            await app(scope, receive, send)

        app = mcp.streamable_http_app()
        uvicorn.run(authorized_mcp, host=MCP_HOST, port=MCP_PORT)
    else:
        mcp.run(transport=transport)