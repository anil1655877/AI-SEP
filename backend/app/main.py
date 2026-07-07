from fastapi import FastAPI, Response, Depends
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.logging import logger
from app.core.exceptions import register_exception_handlers
from app.core.openapi import setup_openapi_customization
from app.core.middleware import register_platform_middlewares
from app.core.redis import redis_manager
from app.core.mongodb import mongo_manager
from app.core.database import engine, get_db
from app.api.v1.endpoints import auth, mfa, sessions, oauth, rbac, test_generation, test_execution, devops, observability, copilot, billing

# FastAPI application bootstrap
app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# ----------------------------------------------------
# Middleware & Exception Registries
# ----------------------------------------------------
# Register CORS policy
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register core platform middlewares (correlation ID, rate limits, timing)
register_platform_middlewares(app)

# Register global custom and request validation exception handlers
register_exception_handlers(app)

# Register OpenAPI customized Swagger specifications
setup_openapi_customization(app)

# Register API Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(mfa.router, prefix=settings.API_V1_STR)
app.include_router(sessions.router, prefix=settings.API_V1_STR)
app.include_router(oauth.router, prefix=settings.API_V1_STR)
app.include_router(rbac.router, prefix=settings.API_V1_STR)
app.include_router(test_generation.router, prefix=settings.API_V1_STR)
app.include_router(test_execution.router, prefix=settings.API_V1_STR)
app.include_router(devops.router, prefix=settings.API_V1_STR)
app.include_router(observability.router, prefix=settings.API_V1_STR)
app.include_router(copilot.router, prefix=settings.API_V1_STR)
app.include_router(billing.router, prefix=settings.API_V1_STR)

# ----------------------------------------------------
# Application Lifecycle Event Handlers
# ----------------------------------------------------
@app.on_event("startup")
async def startup_event() -> None:
    logger.info("Starting AI-SEP application service components...")
    
    # Initialize connection pools
    redis_manager.initialize()
    mongo_manager.initialize()

@app.on_event("shutdown")
async def shutdown_event() -> None:
    logger.info("Gracefully shutting down AI-SEP application service components...")
    
    # Close connection pools
    mongo_manager.close()
    await engine.dispose()

# ----------------------------------------------------
# Core Health & Metrics Endpoints
# ----------------------------------------------------
@app.get("/health", tags=["Monitoring"])
@app.get("/liveness", tags=["Monitoring"])
async def liveness_check() -> dict:
    """Basic service liveness diagnostic check."""
    return {"status": "healthy", "service": "aisep-core-api"}

@app.get("/readiness", tags=["Monitoring"])
async def readiness_check(db: AsyncSession = Depends(get_db)) -> dict:
    """
    Verifies connection channels to PostgreSQL, Redis, and MongoDB
    before allowing load balancer ingress traffic.
    """
    postgres_status = "healthy"
    redis_status = "healthy"
    mongo_status = "healthy"
    
    # Assert PostgreSQL connection
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        logger.error(f"Readiness check: PostgreSQL connection failed: {str(e)}")
        postgres_status = "unhealthy"

    # Assert Redis connection
    try:
        client = redis_manager.get_client()
        await client.ping()
    except Exception as e:
        logger.error(f"Readiness check: Redis connection failed: {str(e)}")
        redis_status = "unhealthy"

    # Assert MongoDB connection
    try:
        db = mongo_manager.get_database()
        await db.command("ping")
    except Exception as e:
        logger.error(f"Readiness check: MongoDB connection failed: {str(e)}")
        mongo_status = "unhealthy"
        
    status = "healthy"
    if "unhealthy" in (postgres_status, redis_status, mongo_status):
        status = "unhealthy"
        
    return {
        "status": status,
        "components": {
            "postgres": postgres_status,
            "redis": redis_status,
            "mongodb": mongo_status
        }
    }

@app.get("/metrics", tags=["Monitoring"])
def metrics_endpoint() -> Response:
    """Exposes native Prometheus instrumentation metrics."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST
    )
