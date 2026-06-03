from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.crew_member import CrewMember
from app.models.user import User
from app.schemas.crew_member import CrewMemberCreate, CrewMemberUpdate


class CrewService:
    """Service handling crew member CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_all(self, skip: int = 0, limit: int = 100, position: Optional[str] = None) -> List[CrewMember]:
        """Get all crew members with optional filtering."""
        query = self.db.query(CrewMember)
        if position:
            query = query.filter(CrewMember.position == position)
        return query.offset(skip).limit(limit).all()

    def get_by_id(self, crew_id: int) -> CrewMember:
        """Get a single crew member by ID."""
        crew = self.db.query(CrewMember).filter(CrewMember.id == crew_id).first()
        if not crew:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Crew member with id {crew_id} not found",
            )
        return crew

    def create(self, crew_data: CrewMemberCreate) -> CrewMember:
        """Create a new crew member profile."""
        # Verify user exists
        user = self.db.query(User).filter(User.id == crew_data.user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with id {crew_data.user_id} not found",
            )

        # Check if user already has crew profile
        existing = self.db.query(CrewMember).filter(CrewMember.user_id == crew_data.user_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already has a crew member profile",
            )

        # Check duplicate employee ID
        existing_emp = self.db.query(CrewMember).filter(CrewMember.employee_id == crew_data.employee_id).first()
        if existing_emp:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Employee ID {crew_data.employee_id} already exists",
            )

        crew_member = CrewMember(**crew_data.model_dump())
        self.db.add(crew_member)
        self.db.commit()
        self.db.refresh(crew_member)
        return crew_member

    def update(self, crew_id: int, crew_data: CrewMemberUpdate) -> CrewMember:
        """Update crew member details."""
        crew = self.get_by_id(crew_id)
        update_data = crew_data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(crew, field, value)

        self.db.commit()
        self.db.refresh(crew)
        return crew

    def delete(self, crew_id: int) -> None:
        """Delete a crew member."""
        crew = self.get_by_id(crew_id)
        self.db.delete(crew)
        self.db.commit()

    def get_schedule(self, crew_id: int) -> dict:
        """Get the flight schedule for a crew member."""
        crew = self.get_by_id(crew_id)
        assignments = crew.assignments
        flights = []
        for assignment in assignments:
            flight = assignment.flight
            flights.append({
                "assignment_id": assignment.id,
                "flight_id": flight.id,
                "flight_number": flight.flight_number,
                "departure_airport": flight.departure_airport,
                "arrival_airport": flight.arrival_airport,
                "departure_time": flight.departure_time.isoformat(),
                "arrival_time": flight.arrival_time.isoformat(),
                "status": flight.status,
                "role_on_flight": assignment.role_on_flight,
            })
        return {
            "crew_member_id": crew.id,
            "employee_id": crew.employee_id,
            "flights": sorted(flights, key=lambda x: x["departure_time"]),
        }
