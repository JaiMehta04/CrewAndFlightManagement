from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.auto_scheduler_service import AutoSchedulerService
from app.core.dependencies import get_current_admin
from app.models.user import User

router = APIRouter()


@router.get("/suggest/{flight_id}")
def suggest_crew_for_flight(
    flight_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """
    Get intelligent crew assignment suggestions for a flight.
    Ranks candidates using a multi-factor scoring algorithm:
    rest compliance, base proximity, workload balance.
    """
    service = AutoSchedulerService(db)
    return service.suggest_crew_for_flight(flight_id)


@router.post("/auto-assign/{flight_id}")
def auto_assign_flight(
    flight_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """
    Automatically assign optimal crew to a flight. Admin only.
    Uses scoring algorithm to select best pilot, co-pilot, and cabin crew.
    """
    service = AutoSchedulerService(db)
    return service.auto_assign_flight(flight_id)


@router.get("/unassigned")
def get_unassigned_flights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Get flights that don't have minimum required crew assigned."""
    service = AutoSchedulerService(db)
    return service.get_unassigned_flights()
