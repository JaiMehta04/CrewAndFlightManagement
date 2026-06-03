# INTERVIEW_PREP.md — Interview Questions & Answers

Comprehensive preparation guide based on this project. Covers all topics interviewers will ask about.

---

## Table of Contents

1. [Project-Specific Questions](#1-project-specific-questions)
2. [System Design Questions](#2-system-design-questions)
3. [Database & DBMS Questions](#3-database--dbms-questions)
4. [OOP Concepts](#4-oop-concepts)
5. [API & REST Questions](#5-api--rest-questions)
6. [Authentication & Security](#6-authentication--security)
7. [Docker & DevOps](#7-docker--devops)
8. [Python & FastAPI Questions](#8-python--fastapi-questions)
9. [Scalability Discussion](#9-scalability-discussion)
10. [Behavioral Questions](#10-behavioral-questions)

---

## 1. Project-Specific Questions

### Q: Tell me about your project.

**A:** "I built an Airline Crew & Flight Management System — a REST API that manages flights, crew members, and intelligent scheduling. Built with FastAPI, SQLAlchemy, and JWT auth. Beyond standard CRUD, it features:
1. A **Fatigue Risk Scoring engine** — a multi-factor 0-10 score analyzing flight hours, consecutive flights, rest adequacy, night flights, and timezone crossings (inspired by ICAO FRMS regulations).
2. An **Auto-Scheduling engine** — a recommendation system that scores crew candidates across 4 dimensions (rest compliance, base proximity, workload balance, conflict-free) and auto-assigns the optimal crew.
3. **Conflict detection** — prevents overlapping flights and enforces minimum rest periods.
All with JWT role-based access, clean layered architecture (routes → services → models), and comprehensive analytics."

---

### Q: What was the most challenging part?

**A:** "Two things: (1) The fatigue scoring algorithm — I had to research actual aviation fatigue science to determine meaningful factors and weights. I chose 5 factors: cumulative flight hours (72h window), flight density (24h), rest adequacy, night flight stress, and route diversity as a timezone proxy. The tricky part was calibrating weights so that scores align with real risk levels. (2) The auto-scheduler's scoring — balancing multiple competing criteria (rest compliance vs. base match vs. workload fairness) and handling hard constraints (eliminate) vs. soft preferences (rank)."

---

### Q: How do you prevent double-booking of crew?

**A:** "Three layers of protection:
1. **Database constraint** — A unique constraint on (flight_id, crew_member_id) in the flight_assignments table prevents exact duplicates at the DB level.
2. **Overlap check** — Before creating an assignment, the service queries all existing assignments for that crew member and checks if any flight times overlap with the new one.
3. **Rest period check** — Even if flights don't overlap, I verify there's sufficient rest time (configurable, default 10 hours) between the arrival of one and departure of the next."

---

### Q: How does the role-based access control work?

**A:** "The JWT token payload contains the user's role. I have two FastAPI dependencies:
- `get_current_user` — Validates the token and returns any active user
- `get_current_admin` — Calls `get_current_user` then checks if `role == 'admin'`, raising a 403 if not

Route handlers declare which dependency they need — read endpoints use `get_current_user`, write endpoints use `get_current_admin`."

---

### Q: Why did you choose FastAPI over Django/Flask?

**A:** "FastAPI offers:
1. **Automatic validation** via Pydantic — less boilerplate code
2. **Auto-generated API docs** (Swagger/OpenAPI) — great for development
3. **Async support** built-in — better performance for I/O-bound operations
4. **Type hints** — IDE support, catch errors early
5. **Dependency injection** — clean, testable architecture
6. **Performance** — one of the fastest Python frameworks (Starlette-based)

Django would be overkill (we don't need its admin panel or template engine), and Flask lacks built-in validation and docs generation."

---

## 2. System Design Questions

### Q: How would you design this system for a real airline?

**A:** "At scale, I'd add:
1. **Microservices** — Split into Flight Service, Crew Service, Scheduling Service, Notification Service
2. **Message Queue** (RabbitMQ/Kafka) — For async communication between services
3. **Redis Cache** — Cache frequently accessed data (flight schedules, crew availability)
4. **Read Replicas** — PostgreSQL replicas for read-heavy queries
5. **Event Sourcing** — Track all state changes for audit compliance
6. **API Gateway** — Rate limiting, request routing, load balancing
7. **Monitoring** — Prometheus + Grafana for metrics, ELK for logs"

---

### Q: How would you handle 10,000 concurrent users?

**A:** "
1. **Horizontal scaling** — Run multiple API instances behind a load balancer
2. **Connection pooling** — SQLAlchemy's pool manages DB connections efficiently
3. **Caching** — Redis for hot data (today's flights, crew rosters)
4. **Database indexing** — Already indexed on flight_number, departure_time, status
5. **Async I/O** — FastAPI supports async endpoints for non-blocking operations
6. **CDN** — For any static assets
7. **Database sharding** — Partition by region if needed"

---

### Q: What happens if two admins try to assign the same crew member simultaneously?

**A:** "This is a **race condition**. My solution:
1. The database UNIQUE constraint `uq_flight_crew` prevents exact duplicate assignments at the DB level — one transaction will fail with an IntegrityError
2. For overlap checking, in a high-concurrency scenario, I'd use **SELECT FOR UPDATE** to lock the crew member's rows during the check
3. Alternatively, use **optimistic locking** with a version column — if the version changed between read and write, retry the operation"

---

## 3. Database & DBMS Questions

### Q: Explain normalization in your schema.

**A:** "My schema is in **Third Normal Form (3NF)**:
- **1NF** — All columns have atomic values (no arrays or nested data)
- **2NF** — No partial dependencies. In flight_assignments, all non-key columns depend on the full composite key (flight_id + crew_member_id)
- **3NF** — No transitive dependencies. User info is in users table, not duplicated in crew_members. Crew_members references users via foreign key."

---

### Q: What indexes did you create and why?

**A:** "
- `ix_users_email` (UNIQUE) — Fast login lookup by email
- `ix_flights_flight_number` (UNIQUE) — Fast flight lookup by number
- `ix_flights_departure_time` — Sorting and range queries on schedules
- `ix_flights_status` — Filtering by flight status
- `ix_crew_members_employee_id` (UNIQUE) — Employee lookup
- `ix_crew_members_position` — Filtering by crew role
- `ix_flight_assignments_flight_id` — Get all crew for a flight
- `ix_flight_assignments_crew_member_id` — Get all flights for a crew member"

---

### Q: What is a foreign key and why use it?

**A:** "A foreign key is a constraint that ensures a column's value exists in another table's primary key. In my schema:
- `crew_members.user_id` references `users.id` — ensures every crew member has a valid user account
- `flight_assignments.flight_id` references `flights.id` — ensures assignments reference existing flights
- `ON DELETE CASCADE` means if a flight is deleted, all its assignments are automatically removed

Benefits: referential integrity, no orphaned records, database-enforced consistency."

---

### Q: Explain ACID properties with examples from your project.

**A:** "
- **Atomicity** — When creating a flight assignment, if the rest period check passes but the INSERT fails, the entire operation rolls back. No partial state.
- **Consistency** — The UNIQUE constraint on (flight_id, crew_member_id) ensures the database never has duplicate assignments.
- **Isolation** — Two simultaneous assignment requests are serialized by PostgreSQL's transaction isolation level.
- **Durability** — Once `db.commit()` returns, the data is written to disk and survives crashes."

---

### Q: What's the difference between SQL JOINs?

**A:** "Using my schema as example:
- **INNER JOIN** — Get crew members WITH user info (only shows crew who have user accounts)
- **LEFT JOIN** — Get all users, with crew info if it exists (shows users without crew profiles too)
- **RIGHT JOIN** — Get all crew members, with user info (rarely used, same as LEFT JOIN reversed)
- **FULL OUTER JOIN** — Get all users AND all crew members, matching where possible

```sql
-- Get crew members with their user details
SELECT u.full_name, c.position, c.employee_id
FROM crew_members c
INNER JOIN users u ON c.user_id = u.id;
```"

---

## 4. OOP Concepts

### Q: Where do you use OOP in this project?

**A:** "
1. **Encapsulation** — Services encapsulate business logic. `SchedulingService` hides complex scheduling rules behind a simple `assign_crew()` method.
2. **Inheritance** — SQLAlchemy models inherit from `Base`. Custom exceptions inherit from `AppException`.
3. **Polymorphism** — Not heavily used, but different endpoint handlers process different request types using the same interface.
4. **Single Responsibility** — Each service class has one job: `AuthService` handles auth, `FlightService` handles flights."

---

### Q: Explain SOLID principles in your code.

**A:** "
- **S (Single Responsibility)** — `AuthService` only handles authentication. `SchedulingService` only handles scheduling rules.
- **O (Open/Closed)** — Adding a new scheduling rule means adding a new check method, not modifying existing ones.
- **L (Liskov Substitution)** — Custom exceptions can be used anywhere `HTTPException` is expected.
- **I (Interface Segregation)** — Schemas have separate Create, Update, and Response models — clients don't see fields they don't need.
- **D (Dependency Inversion)** — Routes depend on the `Session` interface, not a specific database. Swapping PostgreSQL for another DB only requires changing the connection string."

---

## 5. API & REST Questions

### Q: What makes an API RESTful?

**A:** "REST principles I followed:
1. **Stateless** — Each request carries all needed info (JWT token). Server stores no session.
2. **Resource-based URLs** — `/flights/`, `/crew/`, `/assignments/` — nouns, not verbs
3. **HTTP Methods as verbs** — GET (read), POST (create), PUT (update), DELETE (remove)
4. **Proper Status Codes** — 200 (OK), 201 (Created), 204 (No Content), 400 (Bad Request), 401 (Unauthorized), 403 (Forbidden), 404 (Not Found), 409 (Conflict)
5. **Versioning** — `/api/v1/` allows future breaking changes without affecting existing clients"

---

### Q: How do you handle errors in your API?

**A:** "Multiple layers:
1. **Pydantic validation** — Invalid request bodies return 422 with detailed error messages automatically
2. **Service layer exceptions** — Business rule violations raise HTTPException with appropriate codes (400, 404, 409)
3. **Database constraints** — If business logic misses something, DB constraints catch it
4. **Global exception handling** — FastAPI's default handler returns 500 for unexpected errors

Example: Creating a flight with departure_time AFTER arrival_time returns:
```json
{\"detail\": \"Departure time must be before arrival time\"}
```
with status code 400."

---

### Q: What is the difference between PUT and PATCH?

**A:** "
- **PUT** — Replace the entire resource (all fields required)
- **PATCH** — Partial update (only changed fields required)

In my project, I use PUT with `exclude_unset=True` on Pydantic models, which effectively gives PATCH behavior — only provided fields are updated. This is a common pragmatic approach."

---

## 6. Authentication & Security

### Q: How does JWT authentication work?

**A:** "
1. User sends email + password to `/login`
2. Server verifies password hash using bcrypt
3. Server creates JWT token containing: `{sub: user_id, role: admin, exp: timestamp}`
4. Server signs token with secret key using HS256
5. Client stores token and sends it in `Authorization: Bearer <token>` header
6. Server validates signature, checks expiration, extracts user_id
7. Server loads user from database and proceeds with request

JWT is **stateless** — the server doesn't store sessions. The token itself carries the auth info."

---

### Q: How do you store passwords securely?

**A:** "I use **bcrypt** via Passlib:
1. Never store plain text passwords
2. Bcrypt automatically generates a unique random **salt** per password
3. Uses adaptive hashing (configurable work factor) — currently 12 rounds
4. Even if the database is breached, passwords can't be reversed
5. Rainbow table attacks don't work because each hash has a unique salt"

---

### Q: What are common security concerns with JWT?

**A:** "
1. **Token theft** — Mitigated by short expiration (30 min), HTTPS in production
2. **No server-side revocation** — Solutions: short expiry + refresh tokens, or maintain a blacklist
3. **Secret key exposure** — Key stored in environment variables, not code
4. **Algorithm confusion** — I explicitly set `algorithms=[\"HS256\"]` when decoding
5. **XSS attacks** — Frontend should store tokens in memory or httpOnly cookies, not localStorage"

---

## 7. Docker & DevOps

### Q: Why use Docker?

**A:** "
1. **Consistency** — Same environment in development, testing, and production
2. **Isolation** — Each service runs in its own container
3. **Portability** — Deploy anywhere Docker runs (AWS, GCP, Azure, on-prem)
4. **Dependency management** — No "works on my machine" problems
5. **Easy scaling** — Spin up more containers behind a load balancer"

---

### Q: Explain your docker-compose setup.

**A:** "I have two services:
1. **db** (PostgreSQL) — Uses official postgres:15-alpine image, exposes port 5432, uses a named volume for data persistence, has a healthcheck so the API doesn't start before the DB is ready.
2. **api** (FastAPI) — Built from our Dockerfile, depends on db with health condition, runs Alembic migrations then starts Uvicorn. Uses environment variables for configuration.

The `depends_on` with `condition: service_healthy` ensures proper startup order."

---

### Q: What's the difference between a Docker image and container?

**A:** "
- **Image** — A read-only template with instructions for creating a container. Like a class definition. Built from a Dockerfile.
- **Container** — A running instance of an image. Like an object. Has its own filesystem, networking, and process space.
- **Volume** — Persistent storage that outlives containers. My `postgres_data` volume keeps database data even if the container is destroyed."

---

## 8. Python & FastAPI Questions

### Q: What is dependency injection in FastAPI?

**A:** "FastAPI's DI system resolves function parameters automatically. When I write:
```python
def list_flights(db: Session = Depends(get_db)):
```
FastAPI calls `get_db()`, gets a database session, and passes it to my function. Benefits:
1. Reusable — Same DB dependency across all endpoints
2. Testable — Override dependencies in tests
3. Composable — Dependencies can depend on other dependencies
4. Clean — No global state or manual setup"

---

### Q: What is Pydantic and why use it?

**A:** "Pydantic is a data validation library using Python type hints. I use it for:
1. **Request validation** — `FlightCreate` schema ensures flight_number is 2-20 chars, status is one of allowed values
2. **Response serialization** — `FlightResponse` controls exactly what data the client sees
3. **Type coercion** — Automatically converts compatible types
4. **Documentation** — Schema definitions generate OpenAPI docs automatically

If invalid data is sent, Pydantic returns a detailed 422 error without my code needing explicit checks."

---

### Q: Explain Python generators (used in get_db).

**A:** "A generator uses `yield` instead of `return`. In `get_db()`:
```python
def get_db():
    db = SessionLocal()  # Setup
    try:
        yield db         # Provide value (pauses here)
    finally:
        db.close()       # Cleanup (runs after request completes)
```
FastAPI treats this as a context manager — it gets the DB session before the route handler runs, and closes it after the response is sent. This ensures connections are always properly released."

---

## 9. Scalability Discussion

### Q: How would you scale this to handle millions of flights?

**A:** "
1. **Database**:
   - Read replicas for read-heavy queries
   - Partition flight_assignments by date (range partitioning)
   - Archive old flights to cold storage
   - Materialized views for complex reports

2. **Application**:
   - Kubernetes for auto-scaling API pods
   - Redis cache for crew availability and flight schedules
   - Background workers (Celery) for conflict checks and notifications
   - CQRS pattern — separate read and write models

3. **Infrastructure**:
   - CDN for static assets
   - Load balancer (NGINX/AWS ALB)
   - Circuit breakers for external service calls
   - Distributed tracing (Jaeger/Zipkin)"

---

### Q: How would you add real-time notifications?

**A:** "
1. **WebSockets** — FastAPI supports WebSockets natively. Crew members connect and receive assignment/cancellation updates in real-time.
2. **Server-Sent Events** — Simpler alternative for one-way notifications.
3. **Message Queue** — Redis Pub/Sub or RabbitMQ for reliable delivery.
4. **Push Notifications** — For mobile app integration via Firebase/APNs."

---

## 10. Behavioral Questions

### Q: How did you approach building this project?

**A:** "I followed a top-down approach:
1. Defined the database schema first (entities and relationships)
2. Built models and migrations
3. Created Pydantic schemas for validation
4. Implemented services with business logic
5. Connected services to API routes
6. Added authentication and authorization
7. Containerized with Docker
8. Wrote tests

I focused on getting the core scheduling logic right first, then added features incrementally."

---

### Q: How do you handle disagreements about technical decisions?

**A:** "I present data. For example, if someone suggested using MongoDB instead of PostgreSQL for this project, I'd explain:
- Our data is highly relational (crews ↔ flights is a many-to-many relationship)
- We need ACID transactions for scheduling (no double-booking)
- PostgreSQL has better join performance for our query patterns
- But I'd listen to their reasoning — maybe they see scaling concerns I haven't considered

I believe in making decisions based on requirements, not personal preference."

---

### Q: Tell me about a bug you found and fixed.

**A:** "During testing the scheduling logic, I found that my overlap check had a subtle bug. I was checking `new.departure < existing.arrival` but forgot to also check `new.arrival > existing.departure`. This meant a flight that ended BEFORE the existing one started was incorrectly flagged as overlapping. The fix was adding the second condition — both must be true for a real overlap. I added specific test cases for:
- Non-overlapping flights (before and after)
- Exactly adjacent flights (departure equals arrival)
- Partially overlapping flights
- Fully contained flights"

---

## Quick Reference Card

| Topic | Key Points |
|-------|-----------|
| Framework | FastAPI — async, validated, documented |
| Database | PostgreSQL — relational, ACID, indexed |
| ORM | SQLAlchemy — models, relationships, sessions |
| Auth | JWT + bcrypt — stateless, role-based |
| Validation | Pydantic — type-safe, auto-docs |
| Containers | Docker + Compose — consistent, portable |
| Migrations | Alembic — versioned schema changes |
| Architecture | Clean architecture — separated layers |
| Key Feature | Smart scheduling — overlap + rest period checks |
| Testing | Pytest — isolated, repeatable |

---

## Final Tips

1. **Know your code** — Be ready to explain any file in the project
2. **Think about edge cases** — Timezone handling, concurrent requests, null values
3. **Talk about trade-offs** — "I chose X because... the alternative Y would..."
4. **Show awareness of production concerns** — Logging, monitoring, error handling
5. **Be honest** — If you don't know something, say "I'd research that" and describe your approach
