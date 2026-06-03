from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app.middleware.logging_middleware import LoggingMiddleware

# Import all models so they register with Base.metadata
from app.models import user, flight, crew_member, assignment  # noqa: F401

# Path to frontend directory
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup (for SQLite local dev)."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Airline Crew & Flight Management System",
    description="Production-grade API for managing airline flights, crew, and scheduling with "
                "intelligent conflict detection, fatigue scoring, and auto-scheduling recommendations.",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom logging middleware
app.add_middleware(LoggingMiddleware)

# Include API router
app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": "2.0.0",
        "dashboard": "/dashboard",
        "docs": "/docs",
    }


@app.get("/dashboard", tags=["Frontend"])
def serve_dashboard():
    """Serve the frontend dashboard."""
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
