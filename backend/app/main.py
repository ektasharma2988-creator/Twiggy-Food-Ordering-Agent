
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import models before initializing the database.
from backend.app.models import entities

from backend.app.core.database import init_db, SessionLocal
from backend.app.models.entities import DeliveryCoverage
from backend.app.services.seed import seed_data
from backend.app.services.bootstrap_catalogue import bootstrap_catalogue
from backend.app.services.regional_menus import apply_regional_menus
from backend.app.services.demo_nearby import seed_demo_nearby
import os
import json
from pathlib import Path

# Existing commerce router
from backend.app.api.routes import router

# Location router
from backend.app.api.location_routes import router as location_router
from backend.app.api.tracking_routes import router as tracking_router
from backend.app.api.verification_routes import router as verification_router

# Customer authentication router
from backend.app.api.auth_routes import router as auth_router, eval_router

# Genie AI router
from genie.app import router as genie_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("===================================")
    print("Starting Twiggy Food Ordering API")
    print("===================================")

    init_db()
    seed_data()
    if os.getenv("SEED_FULL_CATALOGUE", "true").lower() != "false":
        bootstrap_catalogue()
    apply_regional_menus()
    db = SessionLocal()
    try:
        if db.query(DeliveryCoverage).count() == 0:
            coverage_file = (
                Path(__file__).resolve().parents[1]
                / "app"
                / "data"
                / "delivery_coverage_12_cities.json"
            )
            coverage_defaults = json.loads(coverage_file.read_text(encoding="utf-8"))["coverage"]
            for area in coverage_defaults:
                db.add(DeliveryCoverage(
                    postal_code=area["postal_code"],
                    city=area["city"],
                    state=area["state"],
                    estimated_delivery_minutes=45,
                    is_active=True,
                ))
            db.commit()
    finally:
        db.close()
    # After the city coverage above, which is only loaded into an empty table.
    if os.getenv("SEED_DEMO_NEARBY", "true").lower() != "false":
        seed_demo_nearby()

    print("Database initialized successfully!")
    print("Sample data loaded!")

    yield

    print("Twiggy API shutting down...")


app = FastAPI(
    title="Twiggy Food Ordering API",
    description=(
        "Restaurant search, menus, customer authentication, "
        "carts, food ordering and Genie AI"
    ),
    version="1.2.0",
    lifespan=lifespan
)


cors_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "*").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Existing commerce routes
app.include_router(router)
app.include_router(location_router)
app.include_router(tracking_router)

# Customer authentication routes
app.include_router(auth_router)
app.include_router(verification_router)
app.include_router(eval_router)

# Genie AI routes
app.include_router(genie_router)


@app.get("/")
def home():
    return {
        "project": "Twiggy",
        "message": "Welcome to Twiggy Food Ordering Agent!",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "Twiggy Commerce API"
    }
