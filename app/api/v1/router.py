from fastapi import APIRouter

from app.api.v1.endpoints import auth, flights, crew, assignments, analytics, scheduler

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(flights.router, prefix="/flights", tags=["Flights"])
api_router.include_router(crew.router, prefix="/crew", tags=["Crew"])
api_router.include_router(assignments.router, prefix="/assignments", tags=["Assignments"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics & Fatigue"])
api_router.include_router(scheduler.router, prefix="/scheduler", tags=["Auto-Scheduler"])
