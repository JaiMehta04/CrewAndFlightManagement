from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class AssignmentCreate(BaseModel):
    flight_id: int
    crew_member_id: int
    role_on_flight: str = Field(..., pattern="^(pilot|co_pilot|lead_cabin|cabin_crew)$")


class AssignmentResponse(BaseModel):
    id: int
    flight_id: int
    crew_member_id: int
    role_on_flight: str
    assigned_at: datetime

    class Config:
        from_attributes = True


class ConflictDetail(BaseModel):
    crew_member_id: int
    employee_id: str
    conflict_type: str
    details: str


class ConflictCheckResponse(BaseModel):
    has_conflicts: bool
    conflicts: list[ConflictDetail]
