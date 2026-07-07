import os
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field

class Settings(BaseModel):
    # ----------------------------------------------------
    # Environment Configurations
    # ----------------------------------------------------
    ENVIRONMENT: str = Field(default="production", json_schema_extra={"env": "ENVIRONMENT"})
    DEBUG: bool = Field(default=False, json_schema_extra={"env": "DEBUG"})
    PROJECT_NAME: str = "AI-SEP Core API Gateway"
    API_V1_STR: str = "/api/v1"

    # ----------------------------------------------------
    # Databases & Caches URL
    # ----------------------------------------------------
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://aisep_admin:aisep_secure_password_2026@localhost:5432/aisep_dev",
        json_schema_extra={"env": "DATABASE_URL"}
    )
    MONGO_URL: str = Field(
        default="mongodb://localhost:27017/aisep_telemetry",
        json_schema_extra={"env": "MONGO_URL"}
    )
    MONGO_DB_NAME: str = "aisep_telemetry"
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        json_schema_extra={"env": "REDIS_URL"}
    )
    RABBITMQ_URL: str = Field(
        default="amqp://guest:guest@localhost:5672//",
        json_schema_extra={"env": "RABBITMQ_URL"}
    )
    OLLAMA_URL: str = Field(
        default="http://localhost:11434",
        json_schema_extra={"env": "OLLAMA_URL"}
    )

    # ----------------------------------------------------
    # Security Parameters
    # ----------------------------------------------------
    JWT_SECRET_KEY: str = Field(
        default="super_secret_encryption_key_hash_value_2026",
        json_schema_extra={"env": "JWT_SECRET_KEY"}
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:8080"]

    # ----------------------------------------------------
    # Feature Flags
    # ----------------------------------------------------
    ENABLE_AI_REVIEW: bool = True
    ENABLE_SECURITY_SCANNING: bool = True
    ENABLE_MUTATION_TESTING: bool = False

    # ----------------------------------------------------
    # SMTP / Notifications Settings
    # ----------------------------------------------------
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_SENDER: EmailStr = "noreply@aisep-enterprise.com"

# Instantiate configuration loading environment values
def load_settings() -> Settings:
    # Read environment variables dynamically
    origins_raw = os.getenv("CORS_ORIGINS")
    origins = [o.strip() for o in origins_raw.split(",")] if origins_raw else ["http://localhost:5173", "http://localhost:8080"]
    
    return Settings(
        ENVIRONMENT=os.getenv("ENVIRONMENT", "production"),
        DEBUG=os.getenv("DEBUG", "false").lower() in ("true", "1", "yes"),
        DATABASE_URL=os.getenv("DATABASE_URL", "postgresql+asyncpg://aisep_admin:aisep_secure_password_2026@localhost:5432/aisep_dev"),
        MONGO_URL=os.getenv("MONGO_URL", "mongodb://localhost:27017/aisep_telemetry"),
        REDIS_URL=os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        RABBITMQ_URL=os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672//"),
        OLLAMA_URL=os.getenv("OLLAMA_URL", "http://localhost:11434"),
        JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY", "super_secret_encryption_key_hash_value_2026"),
        CORS_ORIGINS=origins,
        ENABLE_AI_REVIEW=os.getenv("ENABLE_AI_REVIEW", "true").lower() in ("true", "1", "yes"),
        ENABLE_SECURITY_SCANNING=os.getenv("ENABLE_SECURITY_SCANNING", "true").lower() in ("true", "1", "yes"),
        ENABLE_MUTATION_TESTING=os.getenv("ENABLE_MUTATION_TESTING", "false").lower() in ("true", "1", "yes"),
    )

settings = load_settings()
