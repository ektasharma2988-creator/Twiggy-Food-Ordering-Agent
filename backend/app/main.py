
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import models before initializing the database.
from backend.app.models import entities

from backend.app.core.database import init_db
from backend.app.services.seed import seed_data
from backend.app.api.routes import router

# Import Genie AI router
from genie.app import router as genie_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("===================================")
    print("Starting Twiggy Food Ordering API")
    print("===================================")

    init_db()
    seed_data()

    print("Database initialized successfully!")
    print("Sample data loaded!")

    yield

    print("Twiggy API shutting down...")


app = FastAPI(
    title="Twiggy Food Ordering API",
    description="Restaurant search, menus, carts, food ordering and Genie AI",
    version="1.1.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Existing commerce routes
app.include_router(router)

# New Genie AI routes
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
