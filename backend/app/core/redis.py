from typing import Optional
import redis.asyncio as aioredis
from app.core.config import settings
from app.core.logging import logger

class RedisManager:
    """
    Manages connection pooling and standard operations for Redis caches.
    """
    def __init__(self):
        self.pool: Optional[aioredis.ConnectionPool] = None

    def initialize(self) -> None:
        """Initializes connection pool using configuration URL."""
        if not self.pool:
            logger.info("Initializing Redis connection pool...")
            self.pool = aioredis.ConnectionPool.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=100
            )

    def get_client(self) -> aioredis.Redis:
        """Returns a client instance from the pool."""
        if not self.pool:
            self.initialize()
        return aioredis.Redis(connection_pool=self.pool)

    async def get(self, key: str) -> Optional[str]:
        async with self.get_client() as client:
            return await client.get(key)

    async def set(self, key: str, value: str, ttl_seconds: Optional[int] = None) -> None:
        async with self.get_client() as client:
            await client.set(key, value, ex=ttl_seconds)

    async def delete(self, key: str) -> None:
        async with self.get_client() as client:
            await client.delete(key)

    async def increment_rate_limit(self, key: str, window_seconds: int) -> int:
        """
        Increments hit count on rate-limiting bucket key,
        configuring automatic key eviction on first hit.
        """
        async with self.get_client() as client:
            pipe = client.pipeline()
            pipe.incr(key)
            pipe.expire(key, window_seconds, nx=True) # set expire if not already set
            results = await pipe.execute()
            return int(results[0])

redis_manager = RedisManager()
