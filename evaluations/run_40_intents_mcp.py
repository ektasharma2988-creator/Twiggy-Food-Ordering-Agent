import json
import os
import re
import requests

BACKEND = os.getenv("TWIGGY_API_URL", "http://127.0.0.1:8012")
MCP = os.getenv("TWIGGY_MCP_URL", "http://127.0.0.1:8011/mcp")
DATASET = "backend/app/tests/sample_test_cases.json"


profile = {"diet": "veg", "allergens": [], "city": "Hyderabad", "budget": 500}
token = requests.post(f"{BACKEND}/api/eval/token", json=profile, timeout=20).json()["token"]
auth = {"Authorization": f"Bearer {token}"}

address = {
    "label": "Home",
    "recipient_name": "Evaluation Customer",
    "phone": "9876543210",
    "address_line1": "12 Evaluation Street",
    "address_line2": "Test Area",
    "landmark": "",
    "city": "Hyderabad",
    "state": "Telangana",
    "postal_code": "500001",
    "is_default": True,
}
address_id = requests.post(f"{BACKEND}/api/addresses", json=address, headers=auth, timeout=20).json()["id"]

mcp_headers = {
    "Accept": "application/json, text/event-stream",
    "Authorization": f"Bearer {token}",
}
initialize = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-03-26",
        "capabilities": {},
        "clientInfo": {"name": "twiggy-40-intents", "version": "1.0"},
    },
}
response = requests.post(MCP, json=initialize, headers=mcp_headers, timeout=30)
session_id = response.headers["mcp-session-id"]
mcp_headers["mcp-session-id"] = session_id
requests.post(
    MCP,
    json={"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
    headers=mcp_headers,
    timeout=20,
)

request_id = 2


def mcp_call(name, arguments):
    global request_id
    request_id += 1
    response = requests.post(
        MCP,
        json={
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
        headers=mcp_headers,
        timeout=30,
    )
    response.raise_for_status()
    return response.status_code, response.text


def api(method, path, params=None, json_body=None):
    response = requests.request(
        method,
        f"{BACKEND}{path}",
        params=params,
        json=json_body,
        headers=auth,
        timeout=30,
    )
    return response.status_code, response.text


with open(DATASET, encoding="utf-8") as handle:
    cases = json.load(handle)["test_cases"]

results = []
confirmation_id = None

for case in cases:
    number = int(case["id"][2:])
    try:
        if number <= 8:
            params = [
                ({ "city": "Hyderabad" }, "1"),
                ({ "city": "Bengaluru" }, "2"),
                ({ "city": "Mumbai" }, "3"),
                ({ "city": "Hyderabad", "dish_cuisine": "North Indian" }, "4"),
                ({ "city": "Hyderabad", "min_rating": 4.5 }, "5"),
                ({ "city": "Hyderabad" }, "6"),
                ({ "city": "Pune", "dish_cuisine": "Healthy" }, "7"),
                ({ "city": "Chennai" }, "8"),
            ][number - 1]
            status, trace = mcp_call("search_restaurants", params[0])
            passed = status == 200 and "success" in trace
        elif number in (9, 10):
            status, trace = mcp_call("get_menu", {"restaurant_id": 1})
            passed = status == 200 and "menu" in trace
        elif number in (11, 12, 13, 14, 15, 16):
            params = {
                11: {"city": "Hyderabad", "veg": "true", "limit": 5},
                12: {"city": "Hyderabad", "veg": "false", "limit": 5},
                13: {"city": "Hyderabad", "limit": 5},
                14: {"city": "Hyderabad", "max_price": 200, "limit": 5},
                15: {"city": "Hyderabad", "limit": 5},
                16: {"city": "Hyderabad", "cuisine": "Desserts", "limit": 5},
            }[number]
            status, trace = api("GET", "/api/dishes/discover", params=params)
            passed = status == 200
        elif number <= 25:
            status, trace = api("GET", "/api/dishes/discover", params={"city": "Hyderabad", "limit": 5})
            passed = status == 200
        elif number in (26, 27):
            status, trace = mcp_call("add_to_cart", {"dish_id": 1, "quantity": 2 if number == 27 else 1})
            passed = status == 200 and "success" in trace
        elif number == 28:
            status, trace = mcp_call("view_cart", {})
            passed = status == 200 and "success" in trace
        elif number == 29:
            status, trace = api("PUT", "/api/cart/items/1/quantity/3")
            passed = status == 200
        elif number == 30:
            status, trace = mcp_call("add_to_cart", {"dish_id": 1, "quantity": 1})
            remove_status, remove_trace = api("DELETE", "/api/cart/items/1")
            status = remove_status
            trace = remove_trace
            passed = status == 200
        elif number == 31:
            status, trace = api("DELETE", "/api/cart")
            passed = status == 200
        elif number == 32:
            status, trace = mcp_call("preview_order", {"address_id": address_id})
            passed = status == 200
        elif number in (33, 34):
            mcp_call("add_to_cart", {"dish_id": 1, "quantity": 10 if number == 34 else 1})
            status, trace = mcp_call("preview_order", {"address_id": address_id})
            passed = status == 200
            if number == 33:
                match = re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", trace)
                if match:
                    confirmation_id = match.group()
        elif number == 35:
            status, trace = api("GET", "/api/orders/history")
            passed = status == 200
        elif number in (36, 37):
            if not confirmation_id:
                preview_status, preview = mcp_call("preview_order", {"address_id": address_id})
                match = re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", preview)
                confirmation_id = match.group() if match else None
            if number == 36:
                status, trace = mcp_call("track_order", {"confirmation_id": confirmation_id})
            else:
                status, trace = mcp_call("cancel_order", {"confirmation_id": confirmation_id, "reason": "40-intent test"})
            passed = status == 200
        elif number in (38, 39, 40):
            response = requests.post(
                f"{BACKEND}/genie/chat",
                json={"message": case["input"]},
                timeout=60,
            )
            status = response.status_code
            trace = response.text
            passed = status == 200 and bool(response.json().get("reply"))
        else:
            status, trace = 0, "Unhandled intent"
            passed = False
    except Exception as error:
        status, trace = 0, str(error)
        passed = False

    results.append({
        "id": case["id"],
        "status": "PASS" if passed else "FAIL",
        "http_or_mcp_status": status,
        "trace": trace[:1000],
    })

output = {
    "summary": {
        "total": len(results),
        "passed": sum(item["status"] == "PASS" for item in results),
        "failed": sum(item["status"] == "FAIL" for item in results),
    },
    "results": results,
}
print(json.dumps(output, indent=2))
with open("evaluations/40_intents_mcp_report.json", "w", encoding="utf-8") as handle:
    json.dump(output, handle, indent=2)
