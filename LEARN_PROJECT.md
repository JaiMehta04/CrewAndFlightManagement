# LEARN_PROJECT.md — Complete Project Learning Guide

This document explains **every aspect** of the Airline Crew & Flight Management System. After reading this, you'll understand the architecture, code flow, and how to explain it in interviews.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Folder Structure Explained](#2-folder-structure-explained)
3. [How FastAPI Works](#3-how-fastapi-works)
4. [How SQLAlchemy Works](#4-how-sqlalchemy-works)
5. [Database Design & Relationships](#5-database-design--relationships)
6. [Authentication Flow (JWT)](#6-authentication-flow-jwt)
7. [API Endpoints Explained](#7-api-endpoints-explained)
8. [Smart Scheduling Logic](#8-smart-scheduling-logic)
9. [Fatigue Risk Scoring Engine (INNOVATIVE)](#9-fatigue-risk-scoring-engine)
10. [Auto-Scheduling AI (INNOVATIVE)](#10-auto-scheduling-ai)
11. [Analytics Dashboard](#11-analytics-dashboard)
12. [Request Lifecycle](#12-request-lifecycle)
13. [Middleware](#13-middleware)
14. [Running Locally (No Docker)](#14-running-locally)
15. [Testing](#15-testing)
16. [How to Explain in Interviews](#16-how-to-explain-in-interviews)

---

## 1. Project Overview

This system manages:
- **Flights** — Create, schedule, update, and cancel flights
- **Crew Members** — Register pilots, engineers, cabin crew
- **Assignments** — Assign crew to flights with intelligent scheduling
- **Authentication** — Secure access with JWT tokens and role-based permissions

**Real-world relevance:** Airlines like Qatar Airways, Emirates, and Lufthansa use similar systems to ensure crew scheduling follows aviation regulations (rest periods, no overlapping assignments, certification checks).

---

## 2. Folder Structure Explained

```
CrewAndFlightMangement/
├── app/                          # Main application package
│   ├── __init__.py               # Makes 'app' a Python package
│   ├── main.py                   # Application entry point (creates FastAPI instance)
│   │
│   ├── api/                      # API layer — handles HTTP requests
│   │   └── v1/                   # API versioning (v1)
│   │       ├── router.py         # Combines all endpoint routers
│   │       └── endpoints/        # Individual route files
│   │           ├── auth.py       # /auth/* routes
│   │           ├── flights.py    # /flights/* routes
│   │           ├── crew.py       # /crew/* routes
│   │           └── assignments.py # /assignments/* routes
│   │
│   ├── core/                     # Core configuration and security
│   │   ├── config.py             # Environment variables & settings
│   │   ├── security.py           # JWT creation, password hashing
│   │   └── dependencies.py       # FastAPI dependency injection (auth guards)
│   │
│   ├── models/                   # SQLAlchemy ORM models (database tables)
│   │   ├── user.py               # User table model
│   │   ├── flight.py             # Flight table model
│   │   ├── crew_member.py        # CrewMember table model
│   │   └── assignment.py         # FlightAssignment table model
│   │
│   ├── schemas/                  # Pydantic schemas (request/response validation)
│   │   ├── user.py               # User-related schemas
│   │   ├── flight.py             # Flight-related schemas
│   │   ├── crew_member.py        # Crew-related schemas
│   │   └── assignment.py         # Assignment-related schemas
│   │
│   ├── services/                 # Business logic layer
│   │   ├── auth_service.py       # Authentication logic
│   │   ├── flight_service.py     # Flight CRUD logic
│   │   ├── crew_service.py       # Crew CRUD logic
│   │   └── scheduling_service.py # Smart scheduling engine
│   │
│   ├── db/                       # Database configuration
│   │   ├── base.py               # SQLAlchemy Base class
│   │   └── session.py            # Database session factory
│   │
│   ├── middleware/               # Custom middleware
│   │   └── logging_middleware.py # Request logging
│   │
│   └── utils/                    # Utility functions
│       └── exceptions.py         # Custom exception classes
│
├── alembic/                      # Database migration tool
│   ├── env.py                    # Migration environment config
│   ├── script.py.mako            # Migration template
│   └── versions/                 # Migration files
│       └── 001_initial_migration.py
│
├── tests/                        # Test suite
│   └── test_api.py               # API integration tests
│
├── scripts/                      # Utility scripts
│   ├── init.sql                  # Database initialization
│   └── schema.sql                # Full SQL schema reference
│
├── docker-compose.yml            # Multi-container orchestration
├── Dockerfile                    # API container definition
├── requirements.txt              # Python dependencies
├── alembic.ini                   # Alembic configuration
├── .env                          # Environment variables
├── .env.example                  # Template for environment variables
└── .gitignore                    # Git ignore patterns
```

### Why this structure?

This follows **clean architecture** principles:
- **Separation of Concerns** — Each layer has one job
- **Dependency Direction** — Routes → Services → Models (never backwards)
- **Testability** — Services can be tested independently
- **Scalability** — New features just add new files in existing folders

---

## 3. How FastAPI Works

FastAPI is a modern Python web framework built on:
- **Starlette** (for the web parts — routing, middleware, ASGI)
- **Pydantic** (for data validation)

### Key Concepts:

```python
from fastapi import FastAPI

app = FastAPI()  # Create the application instance

@app.get("/")    # Decorator registers this function for GET /
def read_root():
    return {"message": "Hello"}
```

### What happens when a request arrives:

1. Client sends HTTP request → `GET /api/v1/flights/`
2. FastAPI matches the URL to a route handler function
3. **Dependency Injection** resolves parameters (DB session, current user)
4. Pydantic validates request body (if POST/PUT)
5. Route handler calls service layer
6. Service interacts with database via SQLAlchemy
7. Response is serialized through Pydantic response model
8. JSON response sent back to client

### Dependency Injection (DI):

```python
@router.get("/")
def list_flights(
    db: Session = Depends(get_db),           # FastAPI injects DB session
    current_user: User = Depends(get_current_user),  # Injects authenticated user
):
```

FastAPI automatically:
- Calls `get_db()` to get a database session
- Calls `get_current_user()` to validate the JWT token
- If either fails, returns appropriate error before your code runs

---

## 4. How SQLAlchemy Works

SQLAlchemy is an **ORM (Object-Relational Mapper)** — it lets you work with databases using Python classes instead of raw SQL.

### Model Definition:

```python
class Flight(Base):
    __tablename__ = "flights"       # Maps to this database table

    id = Column(Integer, primary_key=True)
    flight_number = Column(String(20), unique=True)
    departure_time = Column(DateTime(timezone=True))
    # ... more columns

    # Relationship — access related objects via Python
    assignments = relationship("FlightAssignment", back_populates="flight")
```

### How queries work:

```python
# SELECT * FROM flights WHERE status = 'scheduled'
flights = db.query(Flight).filter(Flight.status == "scheduled").all()

# INSERT INTO flights (...) VALUES (...)
new_flight = Flight(flight_number="QR101", ...)
db.add(new_flight)
db.commit()
```

### Session Management:

```python
def get_db():
    db = SessionLocal()  # Open connection
    try:
        yield db         # Give it to the route handler
    finally:
        db.close()       # Always close when done
```

This is a **generator dependency** — FastAPI uses it to manage the database connection lifecycle per request.

---

## 5. Database Design & Relationships

### Entity-Relationship Diagram:

```
┌──────────────┐       ┌────────────────┐       ┌──────────────────┐
│    users     │       │  crew_members  │       │     flights      │
├──────────────┤       ├────────────────┤       ├──────────────────┤
│ id (PK)      │──1:1──│ id (PK)        │       │ id (PK)          │
│ email        │       │ user_id (FK)   │       │ flight_number    │
│ hashed_pass  │       │ employee_id    │       │ departure_airport│
│ full_name    │       │ position       │       │ arrival_airport  │
│ role         │       │ license_number │       │ departure_time   │
│ is_active    │       │ is_available   │       │ arrival_time     │
│ created_at   │       │ base_airport   │       │ status           │
│ updated_at   │       │ created_at     │       │ aircraft_type    │
└──────────────┘       └────────┬───────┘       └────────┬─────────┘
                                │                         │
                                │    ┌────────────────┐   │
                                └────│ flight_        │───┘
                                     │ assignments    │
                                     ├────────────────┤
                                     │ id (PK)        │
                                     │ flight_id (FK) │
                                     │ crew_member_id │
                                     │ role_on_flight │
                                     │ assigned_at    │
                                     └────────────────┘
```

### Relationships:
- **User → CrewMember**: One-to-One (every crew member is a user)
- **CrewMember → FlightAssignment**: One-to-Many (a crew member has many assignments)
- **Flight → FlightAssignment**: One-to-Many (a flight has many crew members)
- **CrewMember ↔ Flight**: Many-to-Many (through FlightAssignment junction table)

### Why normalized?
- No data duplication
- Update anomalies prevented
- Referential integrity via foreign keys
- Easy to extend (add more attributes without restructuring)

---

## 6. Authentication Flow (JWT)

### What is JWT?

**JSON Web Token** — a compact, self-contained token that carries user identity information.

Structure: `header.payload.signature`

```
eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIiwicm9sZSI6ImFkbWluIiwiZXhwIjoxNzE3MjAwMDAwfQ.signature
```

### Registration Flow:

```
Client                          Server
  │                               │
  │──POST /auth/register──────────│
  │  {email, password, name}      │
  │                               │
  │                    ┌──────────┤
  │                    │ Hash password with bcrypt
  │                    │ Store user in database
  │                    └──────────┤
  │                               │
  │◄─────────201 Created──────────│
  │  {id, email, name, role}      │
```

### Login Flow:

```
Client                          Server
  │                               │
  │──POST /auth/login─────────────│
  │  {email, password}            │
  │                               │
  │                    ┌──────────┤
  │                    │ Find user by email
  │                    │ Verify password hash
  │                    │ Create JWT token
  │                    └──────────┤
  │                               │
  │◄─────────200 OK──────────────│
  │  {access_token, token_type}   │
```

### Authenticated Request Flow:

```
Client                          Server
  │                               │
  │──GET /flights/ ───────────────│
  │  Authorization: Bearer <token>│
  │                               │
  │                    ┌──────────┤
  │                    │ Extract token from header
  │                    │ Decode JWT (verify signature)
  │                    │ Extract user_id from payload
  │                    │ Load user from database
  │                    │ Check is_active
  │                    └──────────┤
  │                               │
  │◄─────────200 OK──────────────│
  │  [flight1, flight2, ...]      │
```

### Password Security:

```python
# NEVER store plain passwords!
# bcrypt adds a random salt and hashes iteratively
hashed = "$2b$12$LJ3m4u..." # Stored in database

# Verification compares hashes, never decrypts
verify_password("userInput", hashed) → True/False
```

### Role-Based Access Control:

```python
# Any authenticated user
current_user: User = Depends(get_current_user)

# Only admins
current_user: User = Depends(get_current_admin)  # Raises 403 if not admin
```

---

## 7. API Endpoints Explained

### Authentication Endpoints

| Endpoint | Method | Auth Required | Who Can Access |
|----------|--------|---------------|----------------|
| `/api/v1/auth/register` | POST | No | Anyone |
| `/api/v1/auth/login` | POST | No | Anyone |
| `/api/v1/auth/me` | GET | Yes | Any logged-in user |

### Flight Endpoints

| Endpoint | Method | Auth Required | Who Can Access |
|----------|--------|---------------|----------------|
| `/api/v1/flights/` | GET | Yes | All users |
| `/api/v1/flights/{id}` | GET | Yes | All users |
| `/api/v1/flights/` | POST | Yes | Admin only |
| `/api/v1/flights/{id}` | PUT | Yes | Admin only |
| `/api/v1/flights/{id}` | DELETE | Yes | Admin only |

### Crew Endpoints

| Endpoint | Method | Auth Required | Who Can Access |
|----------|--------|---------------|----------------|
| `/api/v1/crew/` | GET | Yes | All users |
| `/api/v1/crew/{id}` | GET | Yes | All users |
| `/api/v1/crew/` | POST | Yes | Admin only |
| `/api/v1/crew/{id}` | PUT | Yes | All users |
| `/api/v1/crew/{id}` | DELETE | Yes | Admin only |
| `/api/v1/crew/{id}/schedule` | GET | Yes | All users |

### Assignment Endpoints

| Endpoint | Method | Auth Required | Who Can Access |
|----------|--------|---------------|----------------|
| `/api/v1/assignments/` | POST | Yes | Admin only |
| `/api/v1/assignments/{id}` | DELETE | Yes | Admin only |
| `/api/v1/assignments/flight/{id}` | GET | Yes | All users |
| `/api/v1/assignments/conflicts` | GET | Yes | Admin only |

-

---

## 8. Smart Scheduling Logic

The scheduling service enforces real aviation rules — this is where real business logic lives.

### Rule 1: No Duplicate Assignments

```python
existing = db.query(FlightAssignment).filter(
    flight_id == target_flight_id,
    crew_member_id == target_crew_id,
).first()
if existing:
    raise HTTPException(400, "Already assigned")
```

### Rule 2: No Overlapping Flights

```python
# Flight A (08:00-14:00) overlaps Flight B (12:00-18:00)
def _check_overlap(crew_id, new_flight):
    for existing_flight in crew_assignments:
        if (new_flight.departure < existing.arrival and
            new_flight.arrival > existing.departure):
            return existing_flight  # CONFLICT!
```

```
Flight A: |==========|
Flight B:       |==========|    ← OVERLAP! Denied.
```

### Rule 3: Minimum Rest Period (10h)

```python
gap = new_flight.departure - existing_flight.arrival
if gap < timedelta(hours=10):
    return existing_flight  # VIOLATION!
```

```
Flight A: |==========|
                     ↕ 6h gap — NOT ENOUGH!
Flight B:                |==========|  ← Denied!

Flight A: |==========|
                     ↕ 12h gap — OK!
Flight C:                       |==========|  ← Allowed!
```

### Rule 4: Availability Check
```python
if not crew_member.is_available:
    raise HTTPException(400, "Crew member not available")
```

---

## 9. Fatigue Risk Scoring Engine (INNOVATIVE)

This is the **most impressive and unique** feature. Real airlines (ICAO, FAA) mandate Fatigue Risk Management Systems (FRMS). Our implementation uses a multi-factor weighted algorithm.

### Fatigue Score: 0-10 Scale

```
┌─────────────────────────────────────────────────────────────┐
│                FATIGUE SCORE CALCULATION                      │
├─────────────────────────────────────────────────────────────┤
│ Factor 1: Flight Hours (72h lookback) → 0-3.0 points        │
│ Factor 2: Consecutive Flights (24h)   → 0-2.5 points        │
│ Factor 3: Rest Period Adequacy        → 0-2.5 points        │
│ Factor 4: Night Flight Ratio          → 0-1.0 points        │
│ Factor 5: Timezone/Route Stress       → 0-1.0 points        │
├─────────────────────────────────────────────────────────────┤
│ TOTAL: 0-10.0                                               │
│   < 4.0 = LOW RISK    → Cleared for duty                   │
│ 4.0-7.0 = MODERATE    → Monitor, avoid night flights        │
│   > 7.0 = HIGH RISK   → Ground immediately!                │
└─────────────────────────────────────────────────────────────┘
```

### Factor Details:

```python
# Factor 1: Cumulative flight hours (max 3.0)
hours_factor = min(total_hours_72h / 20.0 * 3.0, 3.0)

# Factor 2: Flight density (max 2.5)
consecutive_factor = min(flights_24h / MAX_CONSECUTIVE_FLIGHTS * 2.5, 2.5)

# Factor 3: Insufficient rest penalty (max 2.5)
if hours_since_last_flight < MIN_REST_HOURS:
    rest_factor = (1 - hours_since_last / MIN_REST_HOURS) * 2.5

# Factor 4: Night flights (max 1.0)
night_factor = min(night_flights_count / 2.0, 1.0)

# Factor 5: Route diversity = timezone stress (max 1.0)
tz_factor = min(unique_airports_visited / 8.0, 1.0)
```

### Sample Response:
```json
{
  "crew_member_id": 1,
  "employee_id": "CPT-001",
  "fatigue_score": 5.83,
  "risk_level": "MODERATE",
  "factors": {
    "flight_hours_72h": 12.5,
    "hours_factor": 1.88,
    "flights_last_24h": 2,
    "consecutive_factor": 1.25,
    "rest_factor": 1.2,
    "night_flight_factor": 0.5,
    "timezone_stress_factor": 1.0
  },
  "recommendation": "Monitor closely. Avoid assigning night flights or long-haul routes."
}
```

### Why This Is Interview Gold:
- **Algorithm design** — weighted multi-factor scoring
- **Domain knowledge** — ICAO FRMS regulations
- **Actionable output** — risk levels with recommendations
- **Configurable** — thresholds in environment variables

---

## 10. Auto-Scheduling AI (INNOVATIVE)

A **recommendation engine** that scores and ranks crew for optimal flight assignments.

### Scoring Algorithm (0-100 per candidate):

| Criteria | Max Points | Logic |
|----------|-----------|-------|
| Rest Compliance | 30 | More rest = higher score; fail below minimum |
| Base Airport Match | 25 | Same airport as departure = 25, else 5 (deadheading penalty) |
| Workload Balance | 25 | Fewer recent flights = higher score |
| Conflict-Free | 20 | Binary: must pass overlap + rest checks |

### Endpoints:
- `GET /scheduler/suggest/{flight_id}` — Ranked candidates (no action taken)
- `POST /scheduler/auto-assign/{flight_id}` — Auto-assign best crew
- `GET /scheduler/unassigned` — Flights missing minimum crew

### Flow:
```
1. Fetch all available crew
2. For each → check hard constraints (eliminate if fail)
3. Score remaining on 4 dimensions
4. Rank per role (captain, FO, cabin)
5. Auto-assign top picks (1 pilot + 1 FO + 2 cabin)
```

---

## 11. Analytics Dashboard

### Endpoints:
- `GET /analytics/dashboard` — Operational stats (flights, crew, utilization)
- `GET /analytics/workload?days=7` — Per-crew workload analysis
- `GET /analytics/fatigue/{crew_id}` — Individual fatigue score
- `GET /analytics/fatigue` — Fleet-wide fatigue overview with risk distribution

---

## 12. Request Lifecycle

```
HTTP Request → CORS → Logging Middleware → Router → DI (DB + Auth)
  → Pydantic Validation → Service Layer → Database → Response
```

---

## 13. Running Locally (No Docker)

```bash
pip install -r requirements.txt      # Install deps
python -m scripts.seed_data          # Seed demo data
python -m uvicorn app.main:app --reload  # Start server
```

Open http://127.0.0.1:8000/docs for Swagger UI.

**Credentials:** admin@skyline.com / admin123

---

## 14. Testing

```bash
python -m pytest tests/ -v
```

Uses SQLite in-memory DB, isolated per test via fixtures.

---

## 15. How to Explain in Interviews

### 30-Second Pitch:

> "I built a production-grade airline crew management system with FastAPI. Beyond standard CRUD, it features an **intelligent auto-scheduling engine** that scores crew candidates using rest compliance, base proximity, and workload balancing, plus a **fatigue risk scoring system** — a 0-10 multi-factor score based on flight hours, consecutive flights, rest periods, and night flights, inspired by ICAO FRMS regulations."

### Deep-Dive Points:

1. **Fatigue Algorithm** — "5-factor weighted scoring. Configurable thresholds. Produces actionable risk levels."

2. **Auto-Scheduler** — "Multi-criteria recommendation engine. Hard constraints eliminate; soft scores rank."

3. **Conflict Detection** — "Time-range overlap: start₁ < end₂ AND end₁ > start₂. O(n) per crew member."

4. **Architecture** — "Clean layered: Routes → Services → Models. Same code runs on SQLite (dev) or PostgreSQL (prod)."

### Q&A:

**Q: How would you scale this?**
> Redis caching, PostgreSQL connection pooling, Kubernetes, Celery workers for heavy analytics.

**Q: Race condition when two admins assign same crew?**
> DB unique constraint handles atomically. For overlaps: SELECT FOR UPDATE (pessimistic locking).

**Q: How is this different from CRUD?**
> (1) Scheduling with overlap/rest detection. (2) Novel fatigue scoring algorithm. (3) Recommendation-style auto-scheduler.

---

## Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                    CLIENT (Swagger UI / Frontend)                  │
└───────────────────────────────┬──────────────────────────────────┘
                                │ HTTP/JSON
┌───────────────────────────────▼──────────────────────────────────┐
│                           FASTAPI APP                              │
│  ┌────────────┐  ┌───────────────┐  ┌─────────────────────────┐ │
│  │ Middleware  │  │ Auth (JWT+RBAC)│  │ Dependency Injection    │ │
│  └────────────┘  └───────────────┘  └─────────────────────────┘ │
│                                                                    │
│  ┌────────── API Routes ──────────────────────────────────────┐  │
│  │ /auth │ /flights │ /crew │ /assignments │ /analytics │     │  │
│  │                                          /scheduler        │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                │                                   │
│  ┌────────── Services ────────────────────────────────────────┐  │
│  │ Auth │ Flight │ Crew │ Scheduling │ Analytics │ AutoSched  │  │
│  └────────────────────────────────────────────────────────────┘  │
│                                │                                   │
│  ┌────────── Models (SQLAlchemy ORM) ─────────────────────────┐  │
│  │  User  │  Flight  │  CrewMember  │  FlightAssignment       │  │
│  └────────────────────────────────────────────────────────────┘  │
└───────────────────────────────┬──────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────┐
│              SQLite (local dev) / PostgreSQL (production)          │
└──────────────────────────────────────────────────────────────────┘
```

---

## Skills Summary

| Skill | Where |
|-------|-------|
| REST API Design | 30+ endpoints with proper HTTP semantics |
| Authentication | JWT + bcrypt + RBAC |
| Database Design | Normalized, indexed, FK relationships |
| Algorithm Design | Fatigue scoring, auto-scheduling, conflict detection |
| Domain Modeling | Aviation ICAO/FAA regulations |
| Clean Architecture | Layered (routes → services → models) |
| Dependency Injection | FastAPI DI for DB + auth |
| Validation | Pydantic with regex, min/max constraints |
| Testing | Pytest with isolated fixtures |
| Configuration | Environment-based (dev/prod split) |
