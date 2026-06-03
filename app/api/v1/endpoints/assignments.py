from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.assignment import AssignmentCreate, AssignmentResponse, ConflictCheckResponse
from app.services.scheduling_service import SchedulingService
from app.core.dependencies import get_current_user, get_current_admin
from app.models.user import User

router = APIRouter()


@router.post("/", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def assign_crew_to_flight(
    assignment_data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """
    Assign a crew member to a flight. Admin only.
    Validates: no duplicates, no overlaps, minimum rest period, availability.
    """
    service = SchedulingService(db)
    return service.assign_crew(assignment_data)


@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Remove a crew assignment. Admin only."""
    service = SchedulingService(db)
    service.remove_assignment(assignment_id)


@router.get("/flight/{flight_id}", response_model=List[AssignmentResponse])
def get_flight_crew(
    flight_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all crew members assigned to a specific flight."""
    service = SchedulingService(db)
    return service.get_flight_crew(flight_id)


@router.get("/conflicts", response_model=ConflictCheckResponse)
def check_conflicts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Check for scheduling conflicts across all assignments. Admin only."""
    service = SchedulingService(db)
    conflicts = service.check_all_conflicts()
    return ConflictCheckResponse(
        has_conflicts=len(conflicts) > 0,
        conflicts=conflicts,
    )
