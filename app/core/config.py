from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database - SQLite for local dev, PostgreSQL for production
    DATABASE_URL: str = "sqlite:///./crew_flight.db"

    # JWT
    SECRET_KEY: str = "dev-secret-key-not-for-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Application
    MIN_REST_HOURS: int = 10
    MAX_DUTY_HOURS_PER_WEEK: int = 60
    MAX_CONSECUTIVE_FLIGHTS: int = 4
    FATIGUE_THRESHOLD: float = 7.0  # out of 10
    APP_NAME: str = "Airline Crew & Flight Management System"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
