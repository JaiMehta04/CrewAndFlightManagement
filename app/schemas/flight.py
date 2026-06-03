from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class FlightBase(BaseModel):
    flight_number: str = Field(..., min_length=2, max_length=20, examples=["QR101"])
    departure_airport: str = Field(..., min_length=3, max_length=10, examples=["DOH"])
    arrival_airport: str = Field(..., min_length=3, max_length=10, examples=["LHR"])
    departure_time: datetime
    arrival_time: datetime
    aircraft_type: Optional[str] = Field(None, max_length=50, examples=["A380"])


class FlightCreate(FlightBase):
    status: str = Field(default="scheduled", pattern="^(scheduled|boarding|departed|arrived|cancelled|delayed)$")


class FlightUpdate(BaseModel):
    flight_number: Optional[str] = Field(None, min_length=2, max_length=20)
    departure_airport: Optional[str] = Field(None, min_length=3, max_length=10)
    arrival_airport: Optional[str] = Field(None, min_length=3, max_length=10)
    departure_time: Optional[datetime] = None
    arrival_time: Optional[datetime] = None
    status: Optional[str] = Field(None, pattern="^(scheduled|boarding|departed|arrived|cancelled|delayed)$")
    aircraft_type: Optional[str] = Field(None, max_length=50)


class FlightResponse(FlightBase):
    id: int
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
