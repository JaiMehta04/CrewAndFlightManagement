from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CrewMemberBase(BaseModel):
    employee_id: str = Field(..., min_length=3, max_length=50, examples=["EMP001"])
    position: str = Field(..., pattern="^(captain|first_officer|cabin_crew|engineer)$")
    license_number: Optional[str] = Field(None, max_length=100)
    base_airport: str = Field(..., min_length=3, max_length=10, examples=["DOH"])


class CrewMemberCreate(CrewMemberBase):
    user_id: int


class CrewMemberUpdate(BaseModel):
    position: Optional[str] = Field(None, pattern="^(captain|first_officer|cabin_crew|engineer)$")
    license_number: Optional[str] = Field(None, max_length=100)
    is_available: Optional[bool] = None
    base_airport: Optional[str] = Field(None, min_length=3, max_length=10)


class CrewMemberResponse(CrewMemberBase):
    id: int
    user_id: int
    is_available: bool
    created_at: datetime

    class Config:
        from_attributes = True


class CrewScheduleResponse(BaseModel):
    crew_member_id: int
    employee_id: str
    flights: list
