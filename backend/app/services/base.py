from typing import Any, Dict, Generic, List, Optional, TypeVar
from app.repositories.base import BaseRepository, ModelType
from app.core.exceptions import NotFoundException

class BaseService(Generic[ModelType]):
    """
    Generic Base Service layer abstraction wrapping core business validation
    rules over repository database transactions.
    """
    def __init__(self, repository: BaseRepository[ModelType]):
        self.repository = repository

    async def get_by_id(self, id: Any) -> ModelType:
        """Retrieves record or raises NotFoundException if missing."""
        db_obj = await self.repository.get(id)
        if not db_obj:
            raise NotFoundException(f"Resource with ID {id} was not found.")
        return db_obj

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return await self.repository.list(skip=skip, limit=limit)

    async def create_new(self, data: Dict[str, Any]) -> ModelType:
        return await self.repository.create(data)

    async def update_existing(self, id: Any, data: Dict[str, Any]) -> ModelType:
        db_obj = await self.repository.update(id, data)
        if not db_obj:
            raise NotFoundException(f"Resource with ID {id} was not found to update.")
        return db_obj

    async def delete_by_id(self, id: Any) -> None:
        success = await self.repository.soft_delete(id)
        if not success:
            raise NotFoundException(f"Resource with ID {id} was not found to delete.")
