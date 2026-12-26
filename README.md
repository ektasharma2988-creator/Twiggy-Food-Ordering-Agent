# 🍔 Twiggy – AI-Powered Food Ordering Platform

**Twiggy** is an AI-powered food ordering platform designed to simplify restaurant discovery, personalized food recommendations, cart management, and online food ordering.

The project combines a **FastAPI backend, customer authentication, a structured food catalogue, and an AI-powered assistant called Genie** to create a foundation for an intelligent food ordering experience.

The platform considers customer preferences such as dietary requirements, allergens, city, and food budget when supporting food discovery and ordering.

---

## 📌 Project Overview

Twiggy aims to provide a convenient food ordering experience through:

- Restaurant discovery across multiple Indian cities.
- Food and menu browsing.
- Personalized food recommendations.
- Customer registration and login.
- Secure JWT-based authentication.
- Customer profile management.
- Dietary preference and allergen checks.
- Shopping cart management.
- Checkout preview and order confirmation.
- Order tracking and cancellation.
- Genie AI food-ordering assistant.

**Project status:** Backend development and API integration testing completed for the currently implemented features. Customer-facing frontend and several advanced integrations are planned.

---

## ✨ Implemented Features

### 1. Restaurant Discovery
- Restaurant search by city.
- Restaurant rating information.
- Restaurant availability and ordering checks.
- Cuisine and price-based filtering.
- Restaurant menu retrieval.

### 2. Food Catalogue
- 120 sample restaurants.
- 3,000 sample dishes.
- 12 Indian cities represented.
- 25 dishes per restaurant.
- Food categories and dietary classifications.
- Price, ingredients, allergen and nutrition-related fields.

**Data disclaimer:** The generated restaurant and dish catalogue is sample data. Restaurant identities, availability, ingredients, nutrition information and allergen information are illustrative and have not been independently verified. They must not be treated as verified business listings or safety-critical dietary information.

### 3. Customer Authentication
- Customer registration.
- Customer login.
- Unique customer IDs.
- Password hashing using bcrypt.
- JWT access-token authentication.
- Protected customer endpoints.
- Active account validation.

### 4. Customer Profile Management
Customers can:
- View their profiles.
- Update their names.
- Update their city.
- Set dietary preferences.
- Manage allergen preferences.
- Update their food budget.

### 5. Dietary and Allergen Support
- Vegetarian preference checks.
- Non-vegetarian preference checks.
- Jain preference support.
- Allergen conflict checks before adding dishes to the cart.

These checks depend on the catalogue's illustrative data and are not a substitute for restaurant-confirmed ingredient and cross-contamination information.

### 6. Shopping Cart
- Add dishes to the cart.
- Update quantities through repeated additions.
- View cart contents.
- Calculate cart totals.
- Associate cart data with authenticated customers.

### 7. Order Management
- Order preview.
- Confirmation-based order placement.
- Order confirmation IDs.
- Order status retrieval.
- Order cancellation.
- Customer ownership validation.

### 8. Genie AI Assistant
Twiggy includes an AI assistant named **Genie**, powered by Google's Gemini API.

Current functionality includes AI-assisted restaurant and food recommendations.

Natural-language cart operations and full ordering through the assistant are planned enhancements.

---

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Authentication | JWT, PyJWT |
| Password security | bcrypt |
| Validation | Pydantic |
| AI integration | Google Gemini API |
| API documentation | Swagger / OpenAPI |
| Testing | Python unittest |
| Development environment | VS Code |
| Version control | Git and GitHub |

### Planned frontend technologies

- React.js
- Vite
- Tailwind CSS
- Axios
- React Router

---

## 🏗️ Project Structure

```text
Twiggy-Food Ordering Agent/
│
├── backend/
│   └── app/
│       ├── api/
│       │   ├── routes.py
│       │   └── auth_routes.py
│       │
│       ├── core/
│       │   ├── database.py
│       │   ├── security.py
│       │   └── migrate_auth.py
│       │
│       ├── models/
│       │   └── entities.py
│       │
│       ├── schemas/
│       │   ├── auth.py
│       │   └── commerce.py
│       │
│       ├── services/
│       │   ├── seed.py
│       │   └── generate_catalogue.py
│       │
│       └── tests/
│           ├── test_api.py
│           ├── test_sample_cases.py
│           └── sample_test_cases.json
│
├── genie/
│   └── app/
│       └── ...
│
├── mcp_server/
│   └── server.py
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

*Note: This is a representative structure of the current backend. Additional files and directories may exist in the local project.*

---

## ⚙️ Installation and Setup

### Prerequisites

Install the following:

- Python 3.11 or later.
- Git.
- Visual Studio Code.
- pip.

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Navigate into the project:

```bash
cd "Twiggy-Food Ordering Agent"
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r backend/requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root.

Example:

```env
DATABASE_URL=sqlite:///./twiggy.db

TWIGGY_API_URL=http://127.0.0.1:8012

JWT_SECRET_KEY=YOUR_SECURE_RANDOM_SECRET
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60

GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

Replace the placeholder secrets with your own credentials.

**Security:** Never commit `.env`, passwords, JWT secrets, access tokens or API keys to GitHub.

### 5. Start the backend

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8012
```

The API will be available at:

```text
http://127.0.0.1:8012
```

### 6. Open Swagger documentation

```text
http://127.0.0.1:8012/docs
```

OpenAPI JSON:

```text
http://127.0.0.1:8012/openapi.json
```

---

## 🔗 API Endpoints

### Customer Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Register a customer |
| POST | `/api/auth/login` | Customer login |
| GET | `/api/auth/me` | Retrieve customer profile |
| PUT | `/api/auth/me` | Update customer profile |

### Restaurant and Menu

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/restaurants` | Search restaurants |
| GET | `/api/restaurants/{restaurant_id}/menu` | Retrieve restaurant menu |

### Cart

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/cart/items` | Add a dish |
| GET | `/api/cart` | View customer cart |

### Orders

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/orders/preview` | Preview an order |
| POST | `/api/orders/place` | Place a confirmed order |
| GET | `/api/orders/{confirmation_id}` | Retrieve order status |
| POST | `/api/orders/{confirmation_id}/cancel` | Cancel an order |

### Delivery Addresses

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/addresses` | Add an address |
| GET | `/api/addresses` | List customer addresses |
| GET | `/api/addresses/{address_id}` | Retrieve an address |
| PUT | `/api/addresses/{address_id}` | Update an address |
| DELETE | `/api/addresses/{address_id}` | Delete an address |
| POST | `/api/addresses/{address_id}/default` | Set default address |

### Genie AI

| Method | Endpoint | Description |
|---|---|---|
| POST | `/genie/chat` | Chat with the Genie assistant |

Customer-specific endpoints require a

## MCP Server

Twiggy provides a stdio MCP server in `mcp_server/server.py`. VS Code configuration is in `.vscode/mcp.json`.

1. Start Twiggy backend on port 8012:

   ```powershell
   python -m uvicorn backend.app.main:app --reload --port 8012
   ```

2. In VS Code, open **Command Palette → MCP: List Servers**, select `twiggy`, and start it.

3. VS Code prompts for `Twiggy authenticated customer JWT`. Enter a real JWT for protected cart/order tools; public discovery tools can use an empty value.

The MCP configuration:

- Runs `mcp_server/server.py` using Python.
- Uses `http://127.0.0.1:8012` as `TWIGGY_API_URL`.
- Supplies `TWIGGY_ACCESS_TOKEN` through a password prompt rather than storing it in the repository.

Registered tools:

| Tool | Backend operation |
|---|---|
| `search_restaurants` | Restaurant discovery |
| `get_menu` | Restaurant menu retrieval |
| `add_to_cart` | Add a dish to the authenticated customer's cart |
| `view_cart` | Retrieve the authenticated customer's cart |
| `preview_order` | Create an order preview |
| `place_order` | Place a confirmed order |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

For a terminal stdio launch:

```powershell
$env:TWIGGY_API_URL="http://127.0.0.1:8012"
$env:TWIGGY_ACCESS_TOKEN="<authenticated customer JWT>"
python mcp_server/server.py
```

The server has no HTTP browser URL; it communicates with an MCP-compatible client over stdio.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for frontend, backend, MCP, Docker, Render, Railway, Vercel and judge setup.

The repository includes deployment templates, but a hosted public deployment URL and platform secrets must still be configured by the deployer. Localhost URLs are not reachable by remote judges.

## 40 Intent Test Dataset

The curated intent suite is stored in `backend/app/tests/sample_test_cases.json`.

Each of the 40 cases includes:

- unique ID and category;
- natural-language input;
- expected output;
- required parameters;
- expected MCP/backend operation;
- actual output;
- execution status (`PASS`, `FAIL`, `NOT_TESTED`, or `BLOCKED`).

Run the dataset-schema tests:

```powershell
python -m pytest backend/app/tests/test_sample_cases.py -q
```

The supplied cases may initially be `NOT_TESTED` until executed through the real Genie/MCP/backend workflow. This is deliberate: the dataset must not claim successful execution without evidence. Protected and consequential cases require authenticated test fixtures and explicit confirmation.