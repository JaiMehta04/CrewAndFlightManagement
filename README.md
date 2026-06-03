# Airline Crew & Flight Management System

A production-grade backend system for managing airline flights, crew members, and intelligent scheduling — built with FastAPI, SQLAlchemy, and JWT authentication. Features an **AI-powered auto-scheduling engine** and **crew fatigue risk scoring** inspired by ICAO FRMS regulations.

## Innovative Features

- **Fatigue Risk Scoring** — Multi-factor algorithm (0-10 scale) analyzing flight hours, rest, night flights, and route diversity
- **Auto-Scheduling Engine** — Scores and ranks crew candidates for optimal assignment using rest compliance, base proximity, and workload balancing
- **Conflict Detection** — Prevents overlapping flights and enforces mandatory rest periods
- **Crew Analytics Dashboard** — Workload analysis, fleet fatigue overview, utilization metrics
- **JWT Authentication** — Role-based access control (Admin/Crew)
- **Smart Scheduling** — Rule-based engine with 4 validation layers

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI |
| Database | SQLite (local) / PostgreSQL (production) |
| ORM | SQLAlchemy 2.0 |
| Auth | JWT (python-jose) + bcrypt |
| Validation | Pydantic v2 |
| Testing | Pytest |
| Containerization | Docker (optional) |

## Quick Start (Local — No Docker!)

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Seed database with demo data
python -m scripts.seed_data

# 3. Start the server
python -m uvicorn app.main:app --reload

# Open http://127.0.0.1:8000/docs for interactive API docs
```

### Demo Credentials
- **Admin**: admin@skyline.com / admin123
- **Crew**: captain.sharma@skyline.com / crew123

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login and get token |
| GET | `/api/v1/auth/me` | Get current user |

### Flights
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/flights/` | List all flights |
| POST | `/api/v1/flights/` | Create flight (Admin) |
| GET | `/api/v1/flights/{id}` | Get flight details |
| PUT | `/api/v1/flights/{id}` | Update flight (Admin) |
| DELETE | `/api/v1/flights/{id}` | Delete flight (Admin) |

### Crew
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/crew/` | List crew members |
| POST | `/api/v1/crew/` | Add crew member (Admin) |
| GET | `/api/v1/crew/{id}` | Get crew details |
| PUT | `/api/v1/crew/{id}` | Update crew member |
| DELETE | `/api/v1/crew/{id}` | Delete crew member (Admin) |
| GET | `/api/v1/crew/{id}/schedule` | Get crew schedule |

### Assignments
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/assignments/` | Assign crew to flight (Admin) |
| DELETE | `/api/v1/assignments/{id}` | Remove assignment (Admin) |
| GET | `/api/v1/assignments/flight/{id}` | Get flight crew |
| GET | `/api/v1/assignments/conflicts` | Check scheduling conflicts |

### Analytics & Fatigue Scoring
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/dashboard` | Operational stats |
| GET | `/api/v1/analytics/workload?days=7` | Crew workload analysis |
| GET | `/api/v1/analytics/fatigue/{id}` | Individual fatigue score (0-10) |
| GET | `/api/v1/analytics/fatigue` | Fleet-wide fatigue overview |

### Auto-Scheduler
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/scheduler/suggest/{flight_id}` | Get ranked crew suggestions |
| POST | `/api/v1/scheduler/auto-assign/{flight_id}` | Auto-assign optimal crew |
| GET | `/api/v1/scheduler/unassigned` | Flights missing minimum crew |

## Project Structure

```
app/
├── api/
│   └── v1/
│       ├── endpoints/       # Route handlers
│       └── router.py        # API router aggregation
├── core/
│   ├── config.py            # App configuration
│   ├── security.py          # JWT & password utils
│   └── dependencies.py      # FastAPI dependencies
├── models/                  # SQLAlchemy models
├── schemas/                 # Pydantic schemas
├── services/                # Business logic
├── db/
│   ├── session.py           # DB session management
│   └── base.py              # Base model class
├── middleware/              # Custom middleware
├── utils/                   # Utility functions
└── main.py                  # Application entry point
```

## Environment Variables

See `.env.example` for all required variables.

## Documentation

- [LEARN_PROJECT.md](LEARN_PROJECT.md) — Complete project walkthrough
- [INTERVIEW_PREP.md](INTERVIEW_PREP.md) — Interview questions & answers

## License

MIT
