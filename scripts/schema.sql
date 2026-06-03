-- =====================================================
-- Airline Crew & Flight Management System
-- Database Schema (PostgreSQL)
-- =====================================================

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =====================================================
-- USERS TABLE
-- Stores all system users (admins and crew members)
-- =====================================================
CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255) NOT NULL,
    role            VARCHAR(50)  NOT NULL DEFAULT 'crew',
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_users_email ON users(email);

-- =====================================================
-- FLIGHTS TABLE
-- Stores all flight information
-- =====================================================
CREATE TABLE flights (
    id                 SERIAL PRIMARY KEY,
    flight_number      VARCHAR(20)  NOT NULL UNIQUE,
    departure_airport  VARCHAR(10)  NOT NULL,
    arrival_airport    VARCHAR(10)  NOT NULL,
    departure_time     TIMESTAMPTZ  NOT NULL,
    arrival_time       TIMESTAMPTZ  NOT NULL,
    status             VARCHAR(50)  NOT NULL DEFAULT 'scheduled',
    aircraft_type      VARCHAR(50),
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_flights_flight_number ON flights(flight_number);
CREATE INDEX ix_flights_departure_time ON flights(departure_time);
CREATE INDEX ix_flights_status ON flights(status);

-- =====================================================
-- CREW MEMBERS TABLE
-- Extended profile for crew members linked to users
-- =====================================================
CREATE TABLE crew_members (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER      NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    employee_id     VARCHAR(50)  NOT NULL UNIQUE,
    position        VARCHAR(50)  NOT NULL,
    license_number  VARCHAR(100),
    is_available    BOOLEAN      NOT NULL DEFAULT TRUE,
    base_airport    VARCHAR(10)  NOT NULL,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_crew_members_employee_id ON crew_members(employee_id);
CREATE INDEX ix_crew_members_user_id ON crew_members(user_id);
CREATE INDEX ix_crew_members_position ON crew_members(position);

-- =====================================================
-- FLIGHT ASSIGNMENTS TABLE
-- Many-to-many relationship between flights and crew
-- =====================================================
CREATE TABLE flight_assignments (
    id              SERIAL PRIMARY KEY,
    flight_id       INTEGER     NOT NULL REFERENCES flights(id) ON DELETE CASCADE,
    crew_member_id  INTEGER     NOT NULL REFERENCES crew_members(id) ON DELETE CASCADE,
    role_on_flight  VARCHAR(50) NOT NULL,
    assigned_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_flight_crew UNIQUE (flight_id, crew_member_id)
);

CREATE INDEX ix_flight_assignments_flight_id ON flight_assignments(flight_id);
CREATE INDEX ix_flight_assignments_crew_member_id ON flight_assignments(crew_member_id);
