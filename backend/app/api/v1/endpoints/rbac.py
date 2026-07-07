import uuid
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.logging import logger
from app.core.exceptions import NotFoundException, ForbiddenException, ConflictException
from app.core.rbac import get_current_active_user, require_permission
from app.models.auth import User, Role, Permission
from app.schemas.rbac import RoleResponse, RoleCreate, AssignRoleRequest, PermissionResponse

router = APIRouter(prefix="/rbac", tags=["RBAC Administration"])

@router.get("/permissions", response_model=List[PermissionResponse], dependencies=[Depends(require_permission("org:write"))])
async def list_all_permissions(db: AsyncSession = Depends(get_db)):
    """Lists all standard permissions tags defined in system registry."""
    q = select(Permission)
    perms = (await db.execute(q)).scalars().all()
    return perms

@router.get("/roles", response_model=List[RoleResponse], dependencies=[Depends(require_permission("org:write"))])
async def list_organization_roles(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """Lists roles mapped to the authenticated tenant organization."""
    q = select(Role).where(
        Role.organization_id == user.organization_id
    )
    roles = (await db.execute(q)).scalars().all()
    return roles

@router.post("/roles", response_model=RoleResponse, dependencies=[Depends(require_permission("org:write"))])
async def create_custom_role(
    payload: RoleCreate,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Creates a new custom Role for organization and maps permission bindings.
    """
    # Check duplicate
    q_dup = select(Role).where(
        Role.name == payload.name,
        Role.organization_id == user.organization_id
    )
    dup = (await db.execute(q_dup)).scalar_one_or_none()
    if dup:
        raise ConflictException(f"Role with name {payload.name} already exists in organization.")

    role = Role(
        name=payload.name,
        description=payload.description,
        organization_id=user.organization_id
    )
    # Bind permissions list
    for p_name in payload.permissions:
        q_p = select(Permission).where(Permission.name == p_name)
        perm = (await db.execute(q_p)).scalar_one_or_none()
        if perm:
            role.permissions.append(perm)
            
    db.add(role)
    await db.commit()
    await db.refresh(role)

    logger.info(f"Custom organization role created: {payload.name} (Tenant: {user.organization_id})")
    return role

@router.post("/assign", dependencies=[Depends(require_permission("org:write"))])
async def assign_user_role(
    payload: AssignRoleRequest,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Assigns role to a user within tenant workspace boundaries.
    """
    # 1. Fetch user to assign
    q_target = select(User).where(User.id == payload.user_id)
    target_user = (await db.execute(q_target)).scalar_one_or_none()

    if not target_user:
        raise NotFoundException("Target user was not found.")

    if target_user.organization_id != user.organization_id:
        raise ForbiddenException("Action denied: Cannot alter users outside organization boundaries.")

    # 2. Fetch role to assign
    q_role = select(Role).where(
        Role.id == payload.role_id,
        Role.organization_id == user.organization_id
    )
    role = (await db.execute(q_role)).scalar_one_or_none()

    if not role:
        raise NotFoundException("Role was not found inside organization.")

    # Apply assignment
    if role not in target_user.roles:
        target_user.roles.append(role)
        db.add(target_user)
        await db.commit()
        logger.info(f"Role {role.name} successfully assigned to user {target_user.email}")
        
    return {"message": f"Successfully mapped role {role.name} to user {target_user.email}."}
