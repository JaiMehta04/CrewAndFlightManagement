from typing import Optional, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.flight import FlightCreate, FlightUpdate, FlightResponse
from app.services.flight_service import FlightService
from app.core.dependencies import get_current_user, get_current_admin
from app.models.user import User

router = APIRouter()


@router.get("/", response_model=List[FlightResponse])
def list_flights(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all flights with optional status filter."""
    service = FlightService(db)
    return service.get_all(skip=skip, limit=limit, status_filter=status_filter)


@router.get("/{flight_id}", response_model=FlightResponse)
def get_flight(
    flight_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get flight details by ID."""
    service = FlightService(db)
    return service.get_by_id(flight_id)


@router.post("/", response_model=FlightResponse, status_code=status.HTTP_201_CREATED)
def create_flight(
    flight_data: FlightCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Create a new flight. Admin only."""
    service = FlightService(db)
    return service.create(flight_data)


@router.put("/{flight_id}", response_model=FlightResponse)
def update_flight(
    flight_id: int,
    flight_data: FlightUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Update an existing flight. Admin only."""
    service = FlightService(db)
    return service.update(flight_id, flight_data)


@router.delete("/{flight_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_flight(
    flight_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Delete a flight. Admin only."""
    service = FlightService(db)
    service.delete(flight_id)
