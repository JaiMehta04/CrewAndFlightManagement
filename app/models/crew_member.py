from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base


class CrewMember(Base):
    __tablename__ = "crew_members"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    employee_id = Column(String(50), unique=True, nullable=False, index=True)
    position = Column(String(50), nullable=False, index=True)  # captain, first_officer, cabin_crew, engineer
    license_number = Column(String(100), nullable=True)
    is_available = Column(Boolean, default=True, nullable=False)
    base_airport = Column(String(10), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    user = relationship("User", back_populates="crew_profile")
    assignments = relationship("FlightAssignment", back_populates="crew_member", cascade="all, delete-orphan")
