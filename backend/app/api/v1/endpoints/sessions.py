import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.database import get_db
from app.core.logging import logger
from app.core.exceptions import NotFoundException, ForbiddenException
from app.core.rbac import get_current_active_user
from app.models.auth import User, UserSession
from app.schemas.auth import SessionResponse

router = APIRouter(prefix="/sessions", tags=["Session Management"])

@router.get("", response_model=List[SessionResponse])
async def list_active_sessions(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Returns lists of all active logged devices/sessions for the user.
    """
    q = select(UserSession).where(UserSession.user_id == user.id)
    sessions = (await db.execute(q)).scalars().all()
    return sessions

@router.post("/{session_id}/revoke")
async def revoke_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Logs out a specific session/device remotely.
    """
    q = select(UserSession).where(UserSession.id == session_id)
    session_obj = (await db.execute(q)).scalar_one_or_none()

    if not session_obj:
        raise NotFoundException("Target session was not found.")

    if session_obj.user_id != user.id:
        raise ForbiddenException("Action denied: Cannot revoke other users' sessions.")

    await db.delete(session_obj)
    await db.commit()

    logger.info(f"Session {session_id} successfully revoked remotely by User: {user.email}")
    return {"message": "Session has been successfully revoked."}

@router.post("/revoke-all")
async def revoke_all_other_sessions(
    current_session_id: Optional[uuid.UUID] = None, # Optional: if client passes its active session ID, keep it
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Revokes all active sessions for the authenticated user (except current).
    """
    q = delete(UserSession).where(
        UserSession.user_id == user.id,
        UserSession.id != current_session_id
    )
    result = await db.execute(q)
    await db.commit()

    logger.info(f"All other sessions revoked for User: {user.email} (Count: {result.rowcount})")
    return {"message": f"Successfully revoked {result.rowcount} other active sessions."}
