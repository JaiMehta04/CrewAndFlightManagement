from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.analytics_service import AnalyticsService
from app.core.dependencies import get_current_user, get_current_admin
from app.models.user import User

router = APIRouter()


@router.get("/dashboard")
def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get high-level operational dashboard statistics."""
    service = AnalyticsService(db)
    return service.get_dashboard_stats()


@router.get("/workload")
def get_crew_workload(
    days: int = Query(default=7, ge=1, le=30, description="Lookback period in days"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Analyze crew workload distribution over the past N days."""
    service = AnalyticsService(db)
    return service.get_crew_workload(days=days)


@router.get("/fatigue/{crew_member_id}")
def get_fatigue_score(
    crew_member_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate fatigue risk score (0-10) for a specific crew member.

    Factors: flight hours (72h), consecutive flights (24h), rest period,
    night flights, timezone crossings.
    """
    service = AnalyticsService(db)
    return service.calculate_fatigue_score(crew_member_id)


@router.get("/fatigue")
def get_fleet_fatigue_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Get fatigue risk overview for all crew members. Admin only."""
    service = AnalyticsService(db)
    return service.get_fleet_fatigue_overview()
