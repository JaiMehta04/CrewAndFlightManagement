import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.base import Base
from app.db.session import get_db

# Use SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


class TestHealthCheck:
    def test_health(self):
        response = client.get("/")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestAuth:
    def test_register(self):
        response = client.post("/api/v1/auth/register", json={
            "email": "admin@airline.com",
            "password": "securepass123",
            "full_name": "Admin User",
            "role": "admin"
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "admin@airline.com"
        assert data["role"] == "admin"

    def test_register_duplicate_email(self):
        client.post("/api/v1/auth/register", json={
            "email": "test@airline.com",
            "password": "securepass123",
            "full_name": "Test User",
            "role": "crew"
        })
        response = client.post("/api/v1/auth/register", json={
            "email": "test@airline.com",
            "password": "anotherpass123",
            "full_name": "Another User",
            "role": "crew"
        })
        assert response.status_code == 400

    def test_login(self):
        client.post("/api/v1/auth/register", json={
            "email": "login@airline.com",
            "password": "securepass123",
            "full_name": "Login User",
            "role": "admin"
        })
        response = client.post("/api/v1/auth/login", json={
            "email": "login@airline.com",
            "password": "securepass123"
        })
        assert response.status_code == 200
        assert "access_token" in response.json()

    def test_login_wrong_password(self):
        client.post("/api/v1/auth/register", json={
            "email": "wrong@airline.com",
            "password": "securepass123",
            "full_name": "Wrong User",
            "role": "crew"
        })
        response = client.post("/api/v1/auth/login", json={
            "email": "wrong@airline.com",
            "password": "wrongpass"
        })
        assert response.status_code == 401


class TestFlights:
    def _get_admin_token(self):
        client.post("/api/v1/auth/register", json={
            "email": "flightadmin@airline.com",
            "password": "securepass123",
            "full_name": "Flight Admin",
            "role": "admin"
        })
        resp = client.post("/api/v1/auth/login", json={
            "email": "flightadmin@airline.com",
            "password": "securepass123"
        })
        return resp.json()["access_token"]

    def test_create_flight(self):
        token = self._get_admin_token()
        response = client.post("/api/v1/flights/", json={
            "flight_number": "QR101",
            "departure_airport": "DOH",
            "arrival_airport": "LHR",
            "departure_time": "2024-06-01T08:00:00+00:00",
            "arrival_time": "2024-06-01T14:00:00+00:00",
            "aircraft_type": "A380",
            "status": "scheduled"
        }, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 201
        assert response.json()["flight_number"] == "QR101"

    def test_list_flights_unauthorized(self):
        response = client.get("/api/v1/flights/")
        assert response.status_code == 401
