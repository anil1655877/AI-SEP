import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, DateTime, Float, Integer, ForeignKey, JSON, Index, Boolean
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.models.base import BaseModel, Base, GUID

class Metric(BaseModel):
    __tablename__ = "metrics"
    __test__ = False

    name: Mapped[str] = mapped_column(String(255), nullable=False)  # system.cpu, api.response_time
    value: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    tags: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # env, service, host

class AlertRule(BaseModel):
    __tablename__ = "alert_rules"
    __test__ = False

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    metric_name: Mapped[str] = mapped_column(String(255), nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    comparison: Mapped[str] = mapped_column(String(10), default="gt", nullable=False)  # gt, lt, eq, gte, lte
    duration_sec: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    severity: Mapped[str] = mapped_column(String(50), default="warning", nullable=False)  # warning, critical, info
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

class Incident(BaseModel):
    __tablename__ = "incidents"
    __test__ = False

    rule_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("alert_rules.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    severity: Mapped[str] = mapped_column(String(50), default="warning", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)  # active, acknowledged, resolved
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    rule = relationship("AlertRule", backref="incidents")

class TraceSpan(BaseModel):
    __tablename__ = "trace_spans"
    __test__ = False

    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)  # correlation ID
    parent_span_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    span_id: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)  # GET /api/v1/auth, SELECT * FROM users
    service_name: Mapped[str] = mapped_column(String(100), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # tags, errors, SQL statements

class CentralLog(BaseModel):
    __tablename__ = "central_logs"
    __test__ = False

    trace_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)  # Correlation ID
    service_name: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[str] = mapped_column(String(20), default="INFO", nullable=False)  # INFO, WARNING, ERROR, DEBUG
    message: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

class Dashboard(BaseModel):
    __tablename__ = "dashboards"
    __test__ = False

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    layout: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

class AlertNotificationHistory(BaseModel):
    __tablename__ = "alert_notification_history"
    __test__ = False

    incident_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False)
    channel: Mapped[str] = mapped_column(String(50), nullable=False)  # email, slack, teams, discord, webhook
    status: Mapped[str] = mapped_column(String(50), default="sent", nullable=False)  # sent, failed
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    incident = relationship("Incident", backref="notifications")

# Performance indexes
Index("ix_metrics_name_timestamp", Metric.name, Metric.timestamp)
Index("ix_trace_spans_trace_id", TraceSpan.trace_id)
Index("ix_central_logs_trace_id", CentralLog.trace_id)
Index("ix_central_logs_level_timestamp", CentralLog.level, CentralLog.timestamp)
Index("ix_incidents_status", Incident.status)
