from typing import Any, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")

class APIResponse(BaseModel, Generic[T]):
    """Standard API response envelop envelope wrapping data outputs."""
    success: bool = True
    message: Optional[str] = None
    data: Optional[T] = None

class PaginationParams(BaseModel):
    """Query validation params for standard paginated index endpoints."""
    skip: int = Field(default=0, ge=0, description="Offset index from start of records.")
    limit: int = Field(default=20, ge=1, le=100, description="Count of records to return (Max 100).")

class PaginatedResponse(BaseModel, Generic[T]):
    """Standard return wrapper detailing total counts and pages list records."""
    total: int = Field(..., description="Grand total of matches.")
    skip: int = Field(..., description="Current offset index.")
    limit: int = Field(..., description="Requested query size limit.")
    items: List[T] = Field(..., description="Page items payload.")

class SortingParams(BaseModel):
    """General sorting inputs."""
    sort_by: str = Field(default="created_at", description="Target field to sort on.")
    descending: bool = Field(default=True, description="Enforce descending sorting direction.")
