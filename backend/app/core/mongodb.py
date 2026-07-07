from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings
from app.core.logging import logger

class MongoManager:
    """
    Manages client connection life cycles and database mappings for MongoDB.
    """
    def __init__(self):
        self.client: Optional[AsyncIOMotorClient] = None

    def initialize(self) -> None:
        """Establishes Motor client connection."""
        if not self.client:
            logger.info("Initializing MongoDB Async Motor Client...")
            self.client = AsyncIOMotorClient(
                settings.MONGO_URL,
                maxPoolSize=50,
                minPoolSize=10
            )

    def get_database(self):
        """Returns the telemetry database context mapping."""
        if not self.client:
            self.initialize()
        return self.client[settings.MONGO_DB_NAME] # type: ignore

    def close(self) -> None:
        """Closes active database socket pools."""
        if self.client:
            logger.info("Closing MongoDB client connections...")
            self.client.close()
            self.client = None

mongo_manager = MongoManager()
