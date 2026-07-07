import asyncio
import pytest
from typing import AsyncGenerator, Generator
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.main import app
from app.core.database import get_db
from app.models.base import Base
from app.core.redis import redis_manager
from app.core.mongodb import mongo_manager
from app.core.celery import celery_app

# Set Celery to execute tasks synchronously for test assertions
celery_app.conf.task_always_eager = True

# Test database URL: utilizing in-memory SQLite for high-speed automated assertions
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture
async def test_engine():
    """Bootstraps isolated test database engine and tables structures."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    
    import app.core.database
    old_session_local = app.core.database.AsyncSessionLocal
    app.core.database.AsyncSessionLocal = async_sessionmaker(
        bind=engine,
        expire_on_commit=False,
        class_=AsyncSession
    )
    
    async with engine.begin() as conn:
        # Create all tables registered on the base declarative model
        await conn.run_sync(Base.metadata.create_all)
        
    yield engine
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        
    app.core.database.AsyncSessionLocal = old_session_local
    await engine.dispose()

@pytest.fixture
async def db_session(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Yields transactional database session for each test,
    performing automatic rollback to isolate test modifications.
    """
    AsyncSessionLocal = async_sessionmaker(
        bind=test_engine,
        expire_on_commit=False,
        class_=AsyncSession
    )
    
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()

@pytest.fixture(autouse=True)
def mock_redis_mongo(monkeypatch):
    """
    Auto-mocks connection channels for external MongoDB and Redis,
    guaranteeing unit tests can execute isolated from infrastructure nodes.
    """
    # Initialize mock memory databases
    redis_mock_db = {}
    
    async def mock_redis_get(key: str) -> str | None:
        return redis_mock_db.get(key)
        
    async def mock_redis_set(key: str, value: str, ttl_seconds=None):
        redis_mock_db[key] = value
        
    async def mock_redis_incr(key: str, window_seconds=60) -> int:
        current = int(redis_mock_db.get(key, 0))
        redis_mock_db[key] = str(current + 1)
        return current + 1
        
    class MockRedisClient:
        async def ping(self):
            return True
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass

    # Apply monkeypatch mocks to redis_manager methods
    monkeypatch.setattr(redis_manager, "get", mock_redis_get)
    monkeypatch.setattr(redis_manager, "set", mock_redis_set)
    monkeypatch.setattr(redis_manager, "increment_rate_limit", mock_redis_incr)
    monkeypatch.setattr(redis_manager, "get_client", lambda: MockRedisClient())
    monkeypatch.setattr(redis_manager, "initialize", lambda: None)
    
    # Mock MongoDB client commands
    class MockMongoCollection:
        async def insert_one(self, document):
            return True
            
    class MockMongoDB:
        async def command(self, cmd: str):
            return {"ok": 1.0}
            
        def __getattr__(self, name):
            return MockMongoCollection()
            
    monkeypatch.setattr(mongo_manager, "get_database", lambda: MockMongoDB())
    monkeypatch.setattr(mongo_manager, "initialize", lambda: None)
    monkeypatch.setattr(mongo_manager, "close", lambda: None)

@pytest.fixture
async def client(db_session) -> AsyncGenerator[AsyncClient, None]:
    """
    Yields async HTTPX request client connected to the FastAPI instance,
    overriding database dependency injection with the active test session.
    """
    app.dependency_overrides[get_db] = lambda: db_session
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
        
    app.dependency_overrides.clear()
