from datetime import timedelta
from typing import List
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.assignment import FlightAssignment
from app.models.crew_member import CrewMember
from app.models.flight import Flight
from app.schemas.assignment import AssignmentCreate, ConflictDetail
from app.core.config import settings


class SchedulingService:
    """
    Smart scheduling service that enforces airline crew scheduling rules:
    - No duplicate crew assignment to the same flight
    - No overlapping flights for same crew member
    - Mandatory rest period between flights
    - Crew availability checking
    """

    def __init__(self, db: Session):
        self.db = db

    def assign_crew(self, assignment_data: AssignmentCreate) -> FlightAssignment:
        """Assign a crew member to a flight with all validations."""
        # Verify flight exists
        flight = self.db.query(Flight).filter(Flight.id == assignment_data.flight_id).first()
        if not flight:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Flight not found",
            )

        # Verify crew member exists
        crew = self.db.query(CrewMember).filter(CrewMember.id == assignment_data.crew_member_id).first()
        if not crew:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Crew member not found",
            )

        # Check availability
        if not crew.is_available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Crew member {crew.employee_id} is not available",
            )

        # Check duplicate assignment
        existing = (
            self.db.query(FlightAssignment)
            .filter(
                FlightAssignment.flight_id == assignment_data.flight_id,
                FlightAssignment.crew_member_id == assignment_data.crew_member_id,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Crew member is already assigned to this flight",
            )

        # Check overlapping flights
        overlapping = self._check_overlap(crew.id, flight)
        if overlapping:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Schedule conflict: crew member has overlapping flight {overlapping.flight_number}",
            )

        # Check minimum rest period
        rest_violation = self._check_rest_period(crew.id, flight)
        if rest_violation:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Rest period violation: minimum {settings.MIN_REST_HOURS}h rest required. "
                       f"Conflict with flight {rest_violation.flight_number}",
            )

        # All checks passed — create assignment
        assignment = FlightAssignment(**assignment_data.model_dump())
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        return assignment

    def remove_assignment(self, assignment_id: int) -> None:
        """Remove a crew assignment."""
        assignment = self.db.query(FlightAssignment).filter(FlightAssignment.id == assignment_id).first()
        if not assignment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assignment not found",
            )
        self.db.delete(assignment)
        self.db.commit()

    def get_flight_crew(self, flight_id: int) -> List[FlightAssignment]:
        """Get all crew assigned to a flight."""
        flight = self.db.query(Flight).filter(Flight.id == flight_id).first()
        if not flight:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Flight not found",
            )
        return (
            self.db.query(FlightAssignment)
            .filter(FlightAssignment.flight_id == flight_id)
            .all()
        )

    def check_all_conflicts(self) -> List[ConflictDetail]:
        """Check for scheduling conflicts across all assignments."""
        conflicts = []
        crew_members = self.db.query(CrewMember).all()

        for crew in crew_members:
            assignments = (
                self.db.query(FlightAssignment)
                .filter(FlightAssignment.crew_member_id == crew.id)
                .all()
            )
            flights = []
            for a in assignments:
                f = self.db.query(Flight).filter(Flight.id == a.flight_id).first()
                if f:
                    flights.append(f)

            # Sort by departure time
            flights.sort(key=lambda f: f.departure_time)

            # Check overlaps and rest periods between consecutive flights
            for i in range(len(flights) - 1):
                current = flights[i]
                next_flight = flights[i + 1]

                # Overlap check
                if current.arrival_time > next_flight.departure_time:
                    conflicts.append(ConflictDetail(
                        crew_member_id=crew.id,
                        employee_id=crew.employee_id,
                        conflict_type="overlap",
                        details=f"Flights {current.flight_number} and {next_flight.flight_number} overlap",
                    ))

                # Rest period check
                rest_time = next_flight.departure_time - current.arrival_time
                min_rest = timedelta(hours=settings.MIN_REST_HOURS)
                if rest_time < min_rest and current.arrival_time <= next_flight.departure_time:
                    conflicts.append(ConflictDetail(
                        crew_member_id=crew.id,
                        employee_id=crew.employee_id,
                        conflict_type="insufficient_rest",
                        details=f"Only {rest_time.total_seconds() / 3600:.1f}h rest between "
                                f"{current.flight_number} and {next_flight.flight_number} "
                                f"(minimum: {settings.MIN_REST_HOURS}h)",
                    ))

        return conflicts

    def _check_overlap(self, crew_member_id: int, new_flight: Flight):
        """Check if the crew member has any overlapping flights."""
        assignments = (
            self.db.query(FlightAssignment)
            .filter(FlightAssignment.crew_member_id == crew_member_id)
            .all()
        )

        for assignment in assignments:
            existing_flight = self.db.query(Flight).filter(Flight.id == assignment.flight_id).first()
            if not existing_flight:
                continue

            # Check overlap: new flight starts before existing ends AND new flight ends after existing starts
            if (new_flight.departure_time < existing_flight.arrival_time and
                    new_flight.arrival_time > existing_flight.departure_time):
                return existing_flight

        return None

    def _check_rest_period(self, crew_member_id: int, new_flight: Flight):
        """Check if the crew member has sufficient rest between flights."""
        min_rest = timedelta(hours=settings.MIN_REST_HOURS)
        assignments = (
            self.db.query(FlightAssignment)
            .filter(FlightAssignment.crew_member_id == crew_member_id)
            .all()
        )

        for assignment in assignments:
            existing_flight = self.db.query(Flight).filter(Flight.id == assignment.flight_id).first()
            if not existing_flight:
                continue

            # Check rest period: time between arrival of one and departure of next
            # Case 1: existing flight is before new flight
            if existing_flight.arrival_time <= new_flight.departure_time:
                gap = new_flight.departure_time - existing_flight.arrival_time
                if gap < min_rest:
                    return existing_flight

            # Case 2: new flight is before existing flight
            if new_flight.arrival_time <= existing_flight.departure_time:
                gap = existing_flight.departure_time - new_flight.arrival_time
                if gap < min_rest:
                    return existing_flight

        return None
