import uuid
from typing import List, Optional
from pydantic import BaseModel, Field

class PermissionResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None

    class Config:
        from_attributes = True

class RoleCreate(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=255)
    permissions: List[str] = Field(default=[], description="List of permission names to bind.")

class RoleResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    description: Optional[str] = None
    permissions: List[PermissionResponse] = []

    class Config:
        from_attributes = True

class AssignRoleRequest(BaseModel):
    user_id: uuid.UUID
    role_id: uuid.UUID
