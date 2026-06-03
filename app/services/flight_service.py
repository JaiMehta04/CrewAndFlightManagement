from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.flight import Flight
from app.schemas.flight import FlightCreate, FlightUpdate


class FlightService:
    """Service handling flight CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_all(self, skip: int = 0, limit: int = 100, status_filter: Optional[str] = None) -> List[Flight]:
        """Get all flights with optional filtering."""
        query = self.db.query(Flight)
        if status_filter:
            query = query.filter(Flight.status == status_filter)
        return query.order_by(Flight.departure_time.desc()).offset(skip).limit(limit).all()

    def get_by_id(self, flight_id: int) -> Flight:
        """Get a single flight by ID."""
        flight = self.db.query(Flight).filter(Flight.id == flight_id).first()
        if not flight:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Flight with id {flight_id} not found",
            )
        return flight

    def create(self, flight_data: FlightCreate) -> Flight:
        """Create a new flight."""
        # Check duplicate flight number
        existing = self.db.query(Flight).filter(Flight.flight_number == flight_data.flight_number).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Flight {flight_data.flight_number} already exists",
            )

        # Validate departure before arrival
        if flight_data.departure_time >= flight_data.arrival_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Departure time must be before arrival time",
            )

        flight = Flight(**flight_data.model_dump())
        self.db.add(flight)
        self.db.commit()
        self.db.refresh(flight)
        return flight

    def update(self, flight_id: int, flight_data: FlightUpdate) -> Flight:
        """Update an existing flight."""
        flight = self.get_by_id(flight_id)
        update_data = flight_data.model_dump(exclude_unset=True)

        # Validate times if both provided
        dep_time = update_data.get("departure_time", flight.departure_time)
        arr_time = update_data.get("arrival_time", flight.arrival_time)
        if dep_time >= arr_time:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Departure time must be before arrival time",
            )

        for field, value in update_data.items():
            setattr(flight, field, value)

        self.db.commit()
        self.db.refresh(flight)
        return flight

    def delete(self, flight_id: int) -> None:
        """Delete a flight."""
        flight = self.get_by_id(flight_id)
        self.db.delete(flight)
        self.db.commit()
