import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Column, String, DateTime, JSON, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel, Base, GUID

class AuditLog(BaseModel):
    __tablename__ = "audit_logs"
    __test__ = False

    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(255), nullable=False)  # e.g., user.login, pipeline.trigger
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

# Indexes
Index("ix_audit_logs_user_action", AuditLog.user_id, AuditLog.action)
