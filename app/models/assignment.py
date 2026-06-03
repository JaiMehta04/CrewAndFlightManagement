from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base


class FlightAssignment(Base):
    __tablename__ = "flight_assignments"

    id = Column(Integer, primary_key=True, index=True)
    flight_id = Column(Integer, ForeignKey("flights.id", ondelete="CASCADE"), nullable=False, index=True)
    crew_member_id = Column(Integer, ForeignKey("crew_members.id", ondelete="CASCADE"), nullable=False, index=True)
    role_on_flight = Column(String(50), nullable=False)  # pilot, co-pilot, lead_cabin, cabin_crew
    assigned_at = Column(DateTime(timezone=True), server_default=func.now())

    # Unique constraint: a crew member can only be assigned once to a flight
    __table_args__ = (
        UniqueConstraint('flight_id', 'crew_member_id', name='uq_flight_crew'),
    )

    # Relationships
    flight = relationship("Flight", back_populates="assignments")
    crew_member = relationship("CrewMember", back_populates="assignments")
