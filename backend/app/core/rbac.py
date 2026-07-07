from typing import List, Callable
from fastapi import Depends, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.exceptions import ForbiddenException, UnauthenticatedException
from app.core.security import decode_token
from app.core.logging import logger, user_id_ctx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.models.auth import User, Role

security_scheme = HTTPBearer()

async def get_current_user_claims(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme)
) -> dict:
    """
    Decodes bearer access token and parses payload claims.
    Binds the decrypted user identity to the thread contextvars logger.
    """
    token = credentials.credentials
    payload = decode_token(token)
    
    # Context variable binding
    user_id_ctx.set(payload.get("sub", "-"))
    return payload

async def get_current_active_user(
    claims: dict = Depends(get_current_user_claims),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Validates user active status, returning user database entity.
    """
    user_id = claims.get("sub")
    if not user_id:
        raise UnauthenticatedException("Token contains invalid subject parameters.")
        
    q = select(User).where(User.id == user_id, User.deleted_at == None)
    user = (await db.execute(q)).scalar_one_or_none()
    
    if not user or not user.is_active:
        raise UnauthenticatedException("User account is deactivated or missing.")
    return user

class PermissionChecker:
    """
    Dynamic FastAPI dependency validating if current user holds necessary RBAC permissions.
    """
    def __init__(self, required_permission: str):
        self.required_permission = required_permission

    async def __call__(
        self,
        claims: dict = Depends(get_current_user_claims),
        db: AsyncSession = Depends(get_db)
    ) -> None:
        # 1. Fast Path: Verify claims contains permission directly to avoid DB trip
        permissions: List[str] = claims.get("permissions", [])
        if self.required_permission in permissions:
            return
            
        # 2. Slow Path: Query DB roles and associated permissions
        user_id = claims.get("sub")
        q = select(User).where(User.id == user_id)
        user = (await db.execute(q)).scalar_one_or_none()
        
        if user:
            # Check if any role maps to permission
            for role in user.roles:
                # Load permissions for role
                q_p = select(Role).where(Role.id == role.id)
                role_full = (await db.execute(q_p)).scalar_one_or_none()
                if role_full:
                    for p in role_full.permissions:
                        if p.name == self.required_permission:
                            return
                            
        logger.warning(f"RBAC authorization failure: User {user_id} denied permission {self.required_permission}")
        raise ForbiddenException(
            message=f"Access denied: Insufficient privileges. Requires permission: {self.required_permission}"
        )

def require_permission(permission_name: str) -> PermissionChecker:
    """Syntactic shortcut function returning initialized PermissionChecker."""
    return PermissionChecker(permission_name)
