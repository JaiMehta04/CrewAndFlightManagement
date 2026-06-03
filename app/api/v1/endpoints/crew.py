from typing import Optional, List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.crew_member import CrewMemberCreate, CrewMemberUpdate, CrewMemberResponse
from app.services.crew_service import CrewService
from app.core.dependencies import get_current_user, get_current_admin
from app.models.user import User

router = APIRouter()


@router.get("/", response_model=List[CrewMemberResponse])
def list_crew(
    skip: int = 0,
    limit: int = 100,
    position: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all crew members with optional position filter."""
    service = CrewService(db)
    return service.get_all(skip=skip, limit=limit, position=position)


@router.get("/{crew_id}", response_model=CrewMemberResponse)
def get_crew_member(
    crew_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get crew member details by ID."""
    service = CrewService(db)
    return service.get_by_id(crew_id)


@router.post("/", response_model=CrewMemberResponse, status_code=status.HTTP_201_CREATED)
def create_crew_member(
    crew_data: CrewMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Create a new crew member profile. Admin only."""
    service = CrewService(db)
    return service.create(crew_data)


@router.put("/{crew_id}", response_model=CrewMemberResponse)
def update_crew_member(
    crew_id: int,
    crew_data: CrewMemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update crew member details."""
    service = CrewService(db)
    return service.update(crew_id, crew_data)


@router.delete("/{crew_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_crew_member(
    crew_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Delete a crew member. Admin only."""
    service = CrewService(db)
    service.delete(crew_id)


@router.get("/{crew_id}/schedule")
def get_crew_schedule(
    crew_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get the flight schedule for a specific crew member."""
    service = CrewService(db)
    return service.get_schedule(crew_id)
