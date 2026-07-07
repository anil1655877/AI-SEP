import uuid
from typing import Any, Dict, Generic, Iterable, List, Optional, Tuple, Type, TypeVar, Union

from sqlalchemy import select, update, delete, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import BaseModel

T = TypeVar('T', bound=BaseModel)
ModelType = TypeVar('ModelType', bound=BaseModel)

class BaseRepository(Generic[T]):
    """Reusable repository providing generic async CRUD and data-access utilities.

    All concrete repositories should inherit from this class and supply the
    ``model`` attribute pointing to the SQLAlchemy declarative model class.
    """

    model: Type[T]

    def __init__(self, db: AsyncSession):
        self.db = db

    # ---------------------------------------------------------------------
    # Core CRUD operations
    # ---------------------------------------------------------------------
    async def get(self, id: uuid.UUID) -> Optional[T]:
        stmt = select(self.model).where(self.model.id == id, self.model.deleted_at.is_(None))
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create(self, obj_in: Dict[str, Any]) -> T:
        obj = self.model(**obj_in)
        self.db.add(obj)
        await self.db.flush()
        return obj

    async def update(self, id: uuid.UUID, obj_in: Dict[str, Any]) -> Optional[T]:
        stmt = (
            update(self.model)
            .where(self.model.id == id, self.model.deleted_at.is_(None))
            .values(**obj_in)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.db.execute(stmt)
        if result.rowcount == 0:
            return None
        return await self.get(id)

    async def delete(self, id: uuid.UUID) -> bool:
        stmt = (
            update(self.model)
            .where(self.model.id == id, self.model.deleted_at.is_(None))
            .values(deleted_at=func.now())
            .execution_options(synchronize_session="fetch")
        )
        result = await self.db.execute(stmt)
        return result.rowcount > 0

    async def soft_delete(self, id: uuid.UUID) -> bool:
        """Alias for soft delete to align with BaseService calls."""
        return await self.delete(id)

    async def list(self, skip: int = 0, limit: int = 100) -> List[T]:
        """List all non-deleted records."""
        stmt = select(self.model).where(self.model.deleted_at.is_(None)).offset(skip).limit(limit)
        return list((await self.db.execute(stmt)).scalars().all())

    # ---------------------------------------------------------------------
    # Bulk operations
    # ---------------------------------------------------------------------
    async def bulk_create(self, objs: Iterable[Dict[str, Any]]) -> List[T]:
        instances = [self.model(**data) for data in objs]
        self.db.add_all(instances)
        await self.db.flush()
        return instances

    async def bulk_update(self, updates: Iterable[Tuple[uuid.UUID, Dict[str, Any]]]) -> int:
        count = 0
        for id_, data in updates:
            if await self.update(id_, data):
                count += 1
        return count

    async def bulk_delete(self, ids: Iterable[uuid.UUID]) -> int:
        stmt = (
            update(self.model)
            .where(self.model.id.in_(list(ids)), self.model.deleted_at.is_(None))
            .values(deleted_at=func.now())
            .execution_options(synchronize_session="fetch")
        )
        result = await self.db.execute(stmt)
        return result.rowcount

    # ---------------------------------------------------------------------
    # Pagination utilities
    # ---------------------------------------------------------------------
    async def paginate_offset(
        self,
        offset: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        sort: Optional[List[Tuple[str, str]]] = None,
    ) -> Tuple[List[T], int]:
        """Offset-based pagination returning (items, total_count)."""
        stmt = select(self.model).where(self.model.deleted_at.is_(None))
        total_stmt = select(func.count()).select_from(self.model).where(self.model.deleted_at.is_(None))
        if filters:
            for attr, value in filters.items():
                stmt = stmt.where(getattr(self.model, attr) == value)
                total_stmt = total_stmt.where(getattr(self.model, attr) == value)
        if sort:
            for field, direction in sort:
                col = getattr(self.model, field)
                stmt = stmt.order_by(col.asc() if direction.lower() == "asc" else col.desc())
        stmt = stmt.offset(offset).limit(limit)
        items = (await self.db.execute(stmt)).scalars().all()
        total = (await self.db.execute(total_stmt)).scalar_one()
        return list(items), total

    async def paginate_cursor(
        self,
        cursor: Optional[uuid.UUID] = None,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        sort: Optional[List[Tuple[str, str]]] = None,
    ) -> Tuple[List[T], Optional[uuid.UUID]]:
        """Cursor-based pagination using the primary key as cursor.
        Returns (items, next_cursor).
        """
        stmt = select(self.model).where(self.model.deleted_at.is_(None))
        if cursor:
            stmt = stmt.where(self.model.id > cursor)
        if filters:
            for attr, value in filters.items():
                stmt = stmt.where(getattr(self.model, attr) == value)
        if sort:
            for field, direction in sort:
                col = getattr(self.model, field)
                stmt = stmt.order_by(col.asc() if direction.lower() == "asc" else col.desc())
        else:
            stmt = stmt.order_by(self.model.id.asc())
        stmt = stmt.limit(limit)
        items = (await self.db.execute(stmt)).scalars().all()
        next_cursor = items[-1].id if items else None
        return list(items), next_cursor

    # ---------------------------------------------------------------------
    # Search
    # ---------------------------------------------------------------------
    async def search(self, term: str, fields: List[str], limit: int = 50) -> List[T]:
        stmt = select(self.model).where(self.model.deleted_at.is_(None))
        conditions = []
        for field in fields:
            col = getattr(self.model, field)
            conditions.append(col.ilike(f"%{term}%"))
        stmt = stmt.where(or_(*conditions)).limit(limit)
        return list((await self.db.execute(stmt)).scalars().all())

    # ---------------------------------------------------------------------
    # Tenant isolation helper
    # ---------------------------------------------------------------------
    def with_tenant(self, tenant_id: uuid.UUID) -> "BaseRepository":
        self.db = self.db.execution_options(
            statement_filter=lambda stmt: stmt.where(self.model.tenant_id == tenant_id)
        )
        return self
