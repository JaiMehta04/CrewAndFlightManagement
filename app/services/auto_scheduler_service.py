from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models.flight import Flight
from app.models.crew_member import CrewMember
from app.models.assignment import FlightAssignment
from app.core.config import settings


def _make_aware(dt: datetime) -> datetime:
    """Ensure a datetime is timezone-aware (UTC)."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class AutoSchedulerService:
    """
    Intelligent auto-scheduling engine that recommends optimal crew assignments.

    Algorithm considers:
    - Rest period compliance
    - Fatigue scoring
    - Position matching
    - Base airport proximity (reduces deadheading)
    - Workload balancing across crew
    - Certification/position requirements
    """

    def __init__(self, db: Session):
        self.db = db

    def suggest_crew_for_flight(self, flight_id: int) -> Dict[str, Any]:
        """
        Given a flight, suggest the best available crew members for each role.
        Uses a scoring algorithm to rank candidates.
        """
        flight = self.db.query(Flight).filter(Flight.id == flight_id).first()
        if not flight:
            return {"error": "Flight not found"}

        # Get all available crew
        available_crew = (
            self.db.query(CrewMember)
            .filter(CrewMember.is_available == True)
            .all()
        )

        # Score each crew member for this flight
        pilot_candidates = []
        copilot_candidates = []
        cabin_candidates = []

        for crew in available_crew:
            score = self._score_candidate(crew, flight)
            if score is None:
                continue  # Not eligible (conflict or fatigue)

            candidate = {
                "crew_member_id": crew.id,
                "employee_id": crew.employee_id,
                "position": crew.position,
                "base_airport": crew.base_airport,
                "suitability_score": score["total"],
                "score_breakdown": score,
            }

            if crew.position == "captain":
                pilot_candidates.append(candidate)
            elif crew.position == "first_officer":
                copilot_candidates.append(candidate)
            elif crew.position in ("cabin_crew", "engineer"):
                cabin_candidates.append(candidate)

        # Sort by score descending
        pilot_candidates.sort(key=lambda x: x["suitability_score"], reverse=True)
        copilot_candidates.sort(key=lambda x: x["suitability_score"], reverse=True)
        cabin_candidates.sort(key=lambda x: x["suitability_score"], reverse=True)

        return {
            "flight_id": flight_id,
            "flight_number": flight.flight_number,
            "route": f"{flight.departure_airport} → {flight.arrival_airport}",
            "departure_time": flight.departure_time.isoformat(),
            "recommended_crew": {
                "pilot": pilot_candidates[:3],
                "co_pilot": copilot_candidates[:3],
                "cabin_crew": cabin_candidates[:5],
            },
            "auto_assign_ready": len(pilot_candidates) > 0 and len(copilot_candidates) > 0,
        }

    def auto_assign_flight(self, flight_id: int) -> Dict[str, Any]:
        """
        Automatically assign the best crew to a flight based on scoring.
        Creates assignments for: 1 pilot, 1 co-pilot, 2 cabin crew (minimum).
        """
        suggestions = self.suggest_crew_for_flight(flight_id)
        if "error" in suggestions:
            return suggestions

        assignments_made = []
        errors = []

        # Assign best pilot
        if suggestions["recommended_crew"]["pilot"]:
            best_pilot = suggestions["recommended_crew"]["pilot"][0]
            result = self._create_assignment(flight_id, best_pilot["crew_member_id"], "pilot")
            if result:
                assignments_made.append(result)
            else:
                errors.append("Failed to assign pilot")
        else:
            errors.append("No eligible pilot available")

        # Assign best co-pilot
        if suggestions["recommended_crew"]["co_pilot"]:
            best_copilot = suggestions["recommended_crew"]["co_pilot"][0]
            result = self._create_assignment(flight_id, best_copilot["crew_member_id"], "co_pilot")
            if result:
                assignments_made.append(result)
            else:
                errors.append("Failed to assign co-pilot")
        else:
            errors.append("No eligible co-pilot available")

        # Assign top 2 cabin crew
        for cabin in suggestions["recommended_crew"]["cabin_crew"][:2]:
            result = self._create_assignment(flight_id, cabin["crew_member_id"], "cabin_crew")
            if result:
                assignments_made.append(result)

        return {
            "flight_id": flight_id,
            "assignments_created": len(assignments_made),
            "assignments": assignments_made,
            "errors": errors,
            "status": "complete" if not errors else "partial",
        }

    def get_unassigned_flights(self) -> List[Dict[str, Any]]:
        """Find flights that don't have minimum crew assigned."""
        flights = self.db.query(Flight).filter(Flight.status == "scheduled").all()
        unassigned = []

        for flight in flights:
            assignments = (
                self.db.query(FlightAssignment)
                .filter(FlightAssignment.flight_id == flight.id)
                .all()
            )

            roles_filled = [a.role_on_flight for a in assignments]
            missing_roles = []

            if "pilot" not in roles_filled:
                missing_roles.append("pilot")
            if "co_pilot" not in roles_filled:
                missing_roles.append("co_pilot")
            if roles_filled.count("cabin_crew") < 2:
                missing_roles.append(f"cabin_crew (need {2 - roles_filled.count('cabin_crew')} more)")

            if missing_roles:
                unassigned.append({
                    "flight_id": flight.id,
                    "flight_number": flight.flight_number,
                    "route": f"{flight.departure_airport} → {flight.arrival_airport}",
                    "departure_time": flight.departure_time.isoformat(),
                    "crew_assigned": len(assignments),
                    "missing_roles": missing_roles,
                })

        return unassigned

    def _score_candidate(self, crew: CrewMember, flight: Flight) -> Optional[Dict[str, float]]:
        """
        Score a crew member for a flight assignment (0-100).

        Scoring weights:
        - Rest compliance: 30 points
        - Base airport match: 25 points
        - Workload balance: 25 points
        - No conflicts: 20 points (binary - must pass)
        """
        # Hard constraint: check for conflicts
        if self._has_conflict(crew.id, flight):
            return None

        scores = {}

        # Rest compliance score (0-30)
        rest_hours = self._get_rest_hours_before(crew.id, flight)
        if rest_hours is not None:
            if rest_hours < settings.MIN_REST_HOURS:
                return None  # Hard constraint violation
            # More rest = better score (diminishing returns after 2x minimum)
            rest_ratio = min(rest_hours / (settings.MIN_REST_HOURS * 2), 1.0)
            scores["rest_score"] = round(rest_ratio * 30, 1)
        else:
            scores["rest_score"] = 30.0  # No previous flights = fully rested

        # Base airport match (0-25)
        if crew.base_airport == flight.departure_airport:
            scores["base_match_score"] = 25.0
        else:
            scores["base_match_score"] = 5.0  # Deadheading penalty

        # Workload balance (0-25) — fewer recent flights = higher score
        recent_count = self._get_recent_flight_count(crew.id, days=7)
        workload_ratio = max(1 - recent_count / 10.0, 0)
        scores["workload_score"] = round(workload_ratio * 25, 1)

        # Conflict-free bonus (20 — already passed hard constraint)
        scores["conflict_free_score"] = 20.0

        scores["total"] = round(sum(scores.values()), 1)
        return scores

    def _has_conflict(self, crew_member_id: int, flight: Flight) -> bool:
        """Check if assigning this crew member would cause a conflict."""
        assignments = (
            self.db.query(FlightAssignment)
            .filter(FlightAssignment.crew_member_id == crew_member_id)
            .all()
        )

        for a in assignments:
            existing = self.db.query(Flight).filter(Flight.id == a.flight_id).first()
            if not existing:
                continue
            # Overlap check
            if (_make_aware(flight.departure_time) < _make_aware(existing.arrival_time) and
                    _make_aware(flight.arrival_time) > _make_aware(existing.departure_time)):
                return True
        return False

    def _get_rest_hours_before(self, crew_member_id: int, flight: Flight) -> Optional[float]:
        """Get hours of rest before this flight for a crew member."""
        assignments = (
            self.db.query(FlightAssignment)
            .filter(FlightAssignment.crew_member_id == crew_member_id)
            .all()
        )

        last_arrival = None
        for a in assignments:
            existing = self.db.query(Flight).filter(Flight.id == a.flight_id).first()
            if existing and _make_aware(existing.arrival_time) <= _make_aware(flight.departure_time):
                if last_arrival is None or _make_aware(existing.arrival_time) > last_arrival:
                    last_arrival = _make_aware(existing.arrival_time)

        if last_arrival is None:
            return None  # No prior flights
        return (_make_aware(flight.departure_time) - last_arrival).total_seconds() / 3600

    def _get_recent_flight_count(self, crew_member_id: int, days: int = 7) -> int:
        """Count flights in the last N days."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        assignments = (
            self.db.query(FlightAssignment)
            .filter(FlightAssignment.crew_member_id == crew_member_id)
            .all()
        )
        count = 0
        for a in assignments:
            flight = self.db.query(Flight).filter(Flight.id == a.flight_id).first()
            if flight and _make_aware(flight.departure_time) >= cutoff:
                count += 1
        return count

    def _create_assignment(self, flight_id: int, crew_member_id: int, role: str) -> Optional[Dict]:
        """Create a flight assignment."""
        # Check if already assigned
        existing = (
            self.db.query(FlightAssignment)
            .filter(
                FlightAssignment.flight_id == flight_id,
                FlightAssignment.crew_member_id == crew_member_id,
            )
            .first()
        )
        if existing:
            return None

        assignment = FlightAssignment(
            flight_id=flight_id,
            crew_member_id=crew_member_id,
            role_on_flight=role,
        )
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)

        crew = self.db.query(CrewMember).filter(CrewMember.id == crew_member_id).first()
        return {
            "assignment_id": assignment.id,
            "crew_member_id": crew_member_id,
            "employee_id": crew.employee_id if crew else "unknown",
            "role_on_flight": role,
        }
