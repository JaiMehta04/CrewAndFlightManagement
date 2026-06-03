from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.flight import Flight
from app.models.crew_member import CrewMember
from app.models.assignment import FlightAssignment
from app.core.config import settings


def _make_aware(dt: datetime) -> datetime:
    """Ensure a datetime is timezone-aware (UTC)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class AnalyticsService:
    """
    Advanced analytics service providing operational insights:
    - Crew utilization rates
    - Flight load factors
    - Fatigue risk scoring
    - Workload distribution analysis
    """

    def __init__(self, db: Session):
        self.db = db

    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Get high-level operational dashboard statistics."""
        total_flights = self.db.query(Flight).count()
        total_crew = self.db.query(CrewMember).count()
        total_assignments = self.db.query(FlightAssignment).count()
        available_crew = self.db.query(CrewMember).filter(CrewMember.is_available == True).count()

        # Flight status breakdown
        status_counts = (
            self.db.query(Flight.status, func.count(Flight.id))
            .group_by(Flight.status)
            .all()
        )
        flight_status_breakdown = {status: count for status, count in status_counts}

        # Crew position breakdown
        position_counts = (
            self.db.query(CrewMember.position, func.count(CrewMember.id))
            .group_by(CrewMember.position)
            .all()
        )
        crew_position_breakdown = {pos: count for pos, count in position_counts}

        # Average assignments per crew member
        avg_assignments = total_assignments / total_crew if total_crew > 0 else 0

        return {
            "total_flights": total_flights,
            "total_crew_members": total_crew,
            "available_crew": available_crew,
            "unavailable_crew": total_crew - available_crew,
            "total_assignments": total_assignments,
            "avg_assignments_per_crew": round(avg_assignments, 2),
            "flight_status_breakdown": flight_status_breakdown,
            "crew_position_breakdown": crew_position_breakdown,
            "crew_utilization_rate": round((available_crew / total_crew * 100) if total_crew > 0 else 0, 1),
        }

    def get_crew_workload(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Analyze crew workload over the past N days.
        Returns hours worked, number of flights, and workload rating.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        crew_members = self.db.query(CrewMember).all()
        workloads = []

        for crew in crew_members:
            assignments = (
                self.db.query(FlightAssignment)
                .filter(FlightAssignment.crew_member_id == crew.id)
                .all()
            )

            total_hours = 0.0
            flight_count = 0
            for a in assignments:
                flight = self.db.query(Flight).filter(Flight.id == a.flight_id).first()
                if flight and _make_aware(flight.departure_time) >= cutoff:
                    duration = (_make_aware(flight.arrival_time) - _make_aware(flight.departure_time)).total_seconds() / 3600
                    total_hours += duration
                    flight_count += 1

            # Workload rating: percentage of max allowed hours
            max_hours = settings.MAX_DUTY_HOURS_PER_WEEK * (days / 7)
            utilization = (total_hours / max_hours * 100) if max_hours > 0 else 0

            workloads.append({
                "crew_member_id": crew.id,
                "employee_id": crew.employee_id,
                "position": crew.position,
                "total_flight_hours": round(total_hours, 1),
                "flight_count": flight_count,
                "utilization_percent": round(min(utilization, 100), 1),
                "workload_status": self._classify_workload(utilization),
            })

        # Sort by utilization descending
        workloads.sort(key=lambda x: x["utilization_percent"], reverse=True)
        return workloads

    def calculate_fatigue_score(self, crew_member_id: int) -> Dict[str, Any]:
        """
        Calculate a fatigue risk score (0-10) for a crew member based on:
        - Recent flight hours (last 72h)
        - Time since last rest
        - Number of consecutive flights
        - Night flight ratio
        - Timezone crossings (approximated by airport changes)

        Score > 7.0 = HIGH RISK, 4.0-7.0 = MODERATE, < 4.0 = LOW
        """
        crew = self.db.query(CrewMember).filter(CrewMember.id == crew_member_id).first()
        if not crew:
            return {"error": "Crew member not found"}

        now = datetime.now(timezone.utc)
        lookback_72h = now - timedelta(hours=72)
        lookback_24h = now - timedelta(hours=24)

        # Get recent assignments
        assignments = (
            self.db.query(FlightAssignment)
            .filter(FlightAssignment.crew_member_id == crew_member_id)
            .all()
        )

        recent_flights = []
        for a in assignments:
            flight = self.db.query(Flight).filter(Flight.id == a.flight_id).first()
            if flight and _make_aware(flight.departure_time) >= lookback_72h:
                recent_flights.append(flight)

        recent_flights.sort(key=lambda f: f.departure_time)

        # Factor 1: Total flight hours in last 72h (max contribution: 3.0)
        total_hours_72h = sum(
            (_make_aware(f.arrival_time) - _make_aware(f.departure_time)).total_seconds() / 3600
            for f in recent_flights
        )
        hours_factor = min(total_hours_72h / 20.0 * 3.0, 3.0)

        # Factor 2: Flights in last 24h (max contribution: 2.5)
        flights_24h = [f for f in recent_flights if _make_aware(f.departure_time) >= lookback_24h]
        consecutive_factor = min(len(flights_24h) / settings.MAX_CONSECUTIVE_FLIGHTS * 2.5, 2.5)

        # Factor 3: Rest since last flight (max contribution: 2.5)
        rest_factor = 0.0
        if recent_flights:
            last_arrival = max(_make_aware(f.arrival_time) for f in recent_flights)
            hours_since_last = (now - last_arrival).total_seconds() / 3600
            if hours_since_last < settings.MIN_REST_HOURS:
                rest_factor = (1 - hours_since_last / settings.MIN_REST_HOURS) * 2.5

        # Factor 4: Night flights (max contribution: 1.0)
        night_flights = [f for f in recent_flights if f.departure_time.hour < 6 or f.departure_time.hour > 22]
        night_factor = min(len(night_flights) / 2.0, 1.0)

        # Factor 5: Route diversity / timezone stress (max contribution: 1.0)
        unique_airports = set()
        for f in recent_flights:
            unique_airports.add(f.departure_airport)
            unique_airports.add(f.arrival_airport)
        tz_factor = min(len(unique_airports) / 8.0, 1.0)

        # Calculate total score
        fatigue_score = round(hours_factor + consecutive_factor + rest_factor + night_factor + tz_factor, 2)
        fatigue_score = min(fatigue_score, 10.0)

        risk_level = "LOW" if fatigue_score < 4.0 else "MODERATE" if fatigue_score < 7.0 else "HIGH"

        return {
            "crew_member_id": crew_member_id,
            "employee_id": crew.employee_id,
            "fatigue_score": fatigue_score,
            "risk_level": risk_level,
            "factors": {
                "flight_hours_72h": round(total_hours_72h, 1),
                "hours_factor": round(hours_factor, 2),
                "flights_last_24h": len(flights_24h),
                "consecutive_factor": round(consecutive_factor, 2),
                "rest_factor": round(rest_factor, 2),
                "night_flight_factor": round(night_factor, 2),
                "timezone_stress_factor": round(tz_factor, 2),
            },
            "recommendation": self._fatigue_recommendation(risk_level, fatigue_score),
        }

    def get_fleet_fatigue_overview(self) -> Dict[str, Any]:
        """Get fatigue overview for all crew members."""
        crew_members = self.db.query(CrewMember).all()
        scores = []
        risk_distribution = {"LOW": 0, "MODERATE": 0, "HIGH": 0}

        for crew in crew_members:
            result = self.calculate_fatigue_score(crew.id)
            if "error" not in result:
                scores.append(result)
                risk_distribution[result["risk_level"]] += 1

        avg_score = sum(s["fatigue_score"] for s in scores) / len(scores) if scores else 0

        return {
            "total_crew_analyzed": len(scores),
            "average_fatigue_score": round(avg_score, 2),
            "risk_distribution": risk_distribution,
            "high_risk_crew": [s for s in scores if s["risk_level"] == "HIGH"],
            "crew_scores": sorted(scores, key=lambda x: x["fatigue_score"], reverse=True),
        }

    def _classify_workload(self, utilization: float) -> str:
        if utilization > 85:
            return "overloaded"
        elif utilization > 60:
            return "heavy"
        elif utilization > 30:
            return "normal"
        else:
            return "light"

    def _fatigue_recommendation(self, risk_level: str, score: float) -> str:
        if risk_level == "HIGH":
            return "GROUND IMMEDIATELY. Crew member requires mandatory rest before next assignment."
        elif risk_level == "MODERATE":
            return "Monitor closely. Avoid assigning night flights or long-haul routes."
        else:
            return "Cleared for normal duty assignments."
