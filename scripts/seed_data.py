"""
Seed script to populate the database with realistic demo data.
Run with: python -m scripts.seed_data
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timedelta, timezone
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.user import User
from app.models.flight import Flight
from app.models.crew_member import CrewMember
from app.models.assignment import FlightAssignment
from app.core.security import get_password_hash

# Create all tables
Base.metadata.create_all(bind=engine)

db = SessionLocal()


def seed():
    print("🔧 Seeding database with demo data...")

    # Clear existing data
    db.query(FlightAssignment).delete()
    db.query(CrewMember).delete()
    db.query(Flight).delete()
    db.query(User).delete()
    db.commit()

    # ─── USERS ────────────────────────────────────────────────────────
    users = [
        User(email="admin@skyline.com", hashed_password=get_password_hash("admin123"), full_name="Jai Mehta (Admin)", role="admin"),
        User(email="captain.sharma@skyline.com", hashed_password=get_password_hash("crew123"), full_name="Capt. Vikram Sharma", role="crew"),
        User(email="fo.patel@skyline.com", hashed_password=get_password_hash("crew123"), full_name="FO Priya Patel", role="crew"),
        User(email="fo.khan@skyline.com", hashed_password=get_password_hash("crew123"), full_name="FO Arjun Khan", role="crew"),
        User(email="cabin.singh@skyline.com", hashed_password=get_password_hash("crew123"), full_name="Neha Singh", role="crew"),
        User(email="cabin.gupta@skyline.com", hashed_password=get_password_hash("crew123"), full_name="Rahul Gupta", role="crew"),
        User(email="cabin.kumar@skyline.com", hashed_password=get_password_hash("crew123"), full_name="Anita Kumar", role="crew"),
        User(email="captain.williams@skyline.com", hashed_password=get_password_hash("crew123"), full_name="Capt. James Williams", role="crew"),
        User(email="engineer.das@skyline.com", hashed_password=get_password_hash("crew123"), full_name="Sanjay Das", role="crew"),
    ]
    db.add_all(users)
    db.commit()
    for u in users:
        db.refresh(u)
    print(f"  ✅ Created {len(users)} users")

    # ─── CREW MEMBERS ─────────────────────────────────────────────────
    crew_members = [
        CrewMember(user_id=users[1].id, employee_id="CPT-001", position="captain", license_number="ATPL-IN-4521", base_airport="BOM", is_available=True),
        CrewMember(user_id=users[2].id, employee_id="FO-001", position="first_officer", license_number="CPL-IN-7832", base_airport="BOM", is_available=True),
        CrewMember(user_id=users[3].id, employee_id="FO-002", position="first_officer", license_number="CPL-IN-9014", base_airport="DEL", is_available=True),
        CrewMember(user_id=users[4].id, employee_id="CC-001", position="cabin_crew", license_number=None, base_airport="BOM", is_available=True),
        CrewMember(user_id=users[5].id, employee_id="CC-002", position="cabin_crew", license_number=None, base_airport="DEL", is_available=True),
        CrewMember(user_id=users[6].id, employee_id="CC-003", position="cabin_crew", license_number=None, base_airport="BLR", is_available=True),
        CrewMember(user_id=users[7].id, employee_id="CPT-002", position="captain", license_number="ATPL-UK-1203", base_airport="DEL", is_available=True),
        CrewMember(user_id=users[8].id, employee_id="ENG-001", position="engineer", license_number="AME-IN-3345", base_airport="BOM", is_available=False),
    ]
    db.add_all(crew_members)
    db.commit()
    for c in crew_members:
        db.refresh(c)
    print(f"  ✅ Created {len(crew_members)} crew members")

    # ─── FLIGHTS ──────────────────────────────────────────────────────
    now = datetime.now(timezone.utc)
    flights = [
        # Today's flights
        Flight(flight_number="SL101", departure_airport="BOM", arrival_airport="DEL",
               departure_time=now + timedelta(hours=2), arrival_time=now + timedelta(hours=4),
               status="scheduled", aircraft_type="A320"),
        Flight(flight_number="SL102", departure_airport="DEL", arrival_airport="BLR",
               departure_time=now + timedelta(hours=6), arrival_time=now + timedelta(hours=8, minutes=30),
               status="scheduled", aircraft_type="B737"),
        Flight(flight_number="SL103", departure_airport="BOM", arrival_airport="CCU",
               departure_time=now + timedelta(hours=3), arrival_time=now + timedelta(hours=5, minutes=45),
               status="scheduled", aircraft_type="A321"),
        # Tomorrow's flights
        Flight(flight_number="SL201", departure_airport="DEL", arrival_airport="BOM",
               departure_time=now + timedelta(hours=26), arrival_time=now + timedelta(hours=28),
               status="scheduled", aircraft_type="A320"),
        Flight(flight_number="SL202", departure_airport="BLR", arrival_airport="DEL",
               departure_time=now + timedelta(hours=30), arrival_time=now + timedelta(hours=32, minutes=30),
               status="scheduled", aircraft_type="B737"),
        # Night flight (fatigue factor)
        Flight(flight_number="SL301", departure_airport="BOM", arrival_airport="LHR",
               departure_time=now + timedelta(hours=1), arrival_time=now + timedelta(hours=10),
               status="scheduled", aircraft_type="B777"),
        # Past flights (for analytics)
        Flight(flight_number="SL901", departure_airport="BOM", arrival_airport="DEL",
               departure_time=now - timedelta(hours=48), arrival_time=now - timedelta(hours=46),
               status="arrived", aircraft_type="A320"),
        Flight(flight_number="SL902", departure_airport="DEL", arrival_airport="BOM",
               departure_time=now - timedelta(hours=36), arrival_time=now - timedelta(hours=34),
               status="arrived", aircraft_type="A320"),
        Flight(flight_number="SL903", departure_airport="BOM", arrival_airport="BLR",
               departure_time=now - timedelta(hours=20), arrival_time=now - timedelta(hours=18, minutes=30),
               status="arrived", aircraft_type="A321"),
    ]
    db.add_all(flights)
    db.commit()
    for f in flights:
        db.refresh(f)
    print(f"  ✅ Created {len(flights)} flights")

    # ─── ASSIGNMENTS (past flights - to generate analytics data) ──────
    assignments = [
        # Captain Sharma flew SL901, SL902, SL903 (heavy workload - will show fatigue)
        FlightAssignment(flight_id=flights[6].id, crew_member_id=crew_members[0].id, role_on_flight="pilot"),
        FlightAssignment(flight_id=flights[7].id, crew_member_id=crew_members[0].id, role_on_flight="pilot"),
        FlightAssignment(flight_id=flights[8].id, crew_member_id=crew_members[0].id, role_on_flight="pilot"),
        # FO Patel flew SL901 and SL902
        FlightAssignment(flight_id=flights[6].id, crew_member_id=crew_members[1].id, role_on_flight="co_pilot"),
        FlightAssignment(flight_id=flights[7].id, crew_member_id=crew_members[1].id, role_on_flight="co_pilot"),
        # Cabin crew on past flights
        FlightAssignment(flight_id=flights[6].id, crew_member_id=crew_members[3].id, role_on_flight="cabin_crew"),
        FlightAssignment(flight_id=flights[7].id, crew_member_id=crew_members[3].id, role_on_flight="cabin_crew"),
        FlightAssignment(flight_id=flights[8].id, crew_member_id=crew_members[4].id, role_on_flight="cabin_crew"),
    ]
    db.add_all(assignments)
    db.commit()
    print(f"  ✅ Created {len(assignments)} assignments")

    # ─── SUMMARY ──────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("🎉 DATABASE SEEDED SUCCESSFULLY!")
    print("=" * 60)
    print(f"\n📋 Demo Credentials:")
    print(f"   Admin:  admin@skyline.com / admin123")
    print(f"   Crew:   captain.sharma@skyline.com / crew123")
    print(f"\n🚀 Start the server: uvicorn app.main:app --reload")
    print(f"📖 API Docs: http://127.0.0.1:8000/docs")
    print(f"\n💡 Try these endpoints after login:")
    print(f"   GET  /api/v1/analytics/dashboard    → Operational stats")
    print(f"   GET  /api/v1/analytics/fatigue/1    → Fatigue score for Capt. Sharma")
    print(f"   GET  /api/v1/analytics/fatigue      → Fleet-wide fatigue overview")
    print(f"   GET  /api/v1/analytics/workload     → Crew workload analysis")
    print(f"   GET  /api/v1/scheduler/suggest/1    → Auto-scheduling suggestions")
    print(f"   POST /api/v1/scheduler/auto-assign/1 → Auto-assign crew to flight")
    print(f"   GET  /api/v1/scheduler/unassigned   → Flights needing crew")
    print("=" * 60)


if __name__ == "__main__":
    seed()
    db.close()
