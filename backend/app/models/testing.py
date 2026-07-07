from datetime import datetime
import uuid
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, JSON, Index, Boolean
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.models.base import BaseModel, Base, GUID

if TYPE_CHECKING:
    from app.models.agile import Repository

"""Models for the AI Test Generation Platform.
All models inherit from BaseModel which provides audit fields, soft delete,
optimistic locking, and tenant isolation.
"""

class TestSuite(BaseModel):
    __tablename__ = "test_suites"
    __test__ = False

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    repository_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    created_by_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    repository = relationship("Repository", back_populates="test_suites")
    created_by = relationship("User", backref="created_test_suites")
    test_cases: Mapped[List["TestCase"]] = relationship(back_populates="suite", cascade="all, delete-orphan")

class TestCase(BaseModel):
    __tablename__ = "test_cases"
    __test__ = False

    suite_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    source_file: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)  # relative path
    line_start: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    line_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    generated_code: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)  # pending, passed, failed, flaky
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_result: Mapped[Optional[JSON]] = mapped_column(JSON, nullable=True)  # store result summary

    suite = relationship("TestSuite", back_populates="test_cases")
    runs: Mapped[List["TestRun"]] = relationship(back_populates="test_case", cascade="all, delete-orphan")

class TestExecutionJob(BaseModel):
    __tablename__ = "test_execution_jobs"
    __test__ = False

    suite_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="queued", nullable=False)  # queued, running, completed, failed, cancelled
    trigger_type: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)  # manual, scheduled, webhook
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)  # low, medium, high
    environment_config: Mapped[Optional[JSON]] = mapped_column(JSON, nullable=True)  # browser, os, env_vars, etc.
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    suite = relationship("TestSuite", backref="execution_jobs")
    runs: Mapped[List["TestRun"]] = relationship(back_populates="execution_job", cascade="all, delete-orphan")

class TestSchedule(BaseModel):
    __tablename__ = "test_schedules"
    __test__ = False

    suite_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    cron_expression: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    next_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=3600, nullable=False)
    retry_policy: Mapped[Optional[JSON]] = mapped_column(JSON, nullable=True)  # {"max_retries": 3, "delay_seconds": 10}
    environment_config: Mapped[Optional[JSON]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    suite = relationship("TestSuite", backref="schedules")
    created_by = relationship("User", backref="created_schedules")

class TestRun(BaseModel):
    __tablename__ = "test_runs"
    __test__ = False

    test_case_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False)
    execution_job_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("test_execution_jobs.id", ondelete="CASCADE"), nullable=True)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    log_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)  # link to stored logs
    result: Mapped[Optional[JSON]] = mapped_column(JSON, nullable=True)  # full result payload

    test_case = relationship("TestCase", back_populates="runs")
    execution_job = relationship("TestExecutionJob", back_populates="runs")

class CoverageReport(BaseModel):
    __tablename__ = "coverage_reports"

    suite_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    total_coverage: Mapped[float] = mapped_column(Integer, nullable=False)  # percentage * 100
    file_coverage: Mapped[JSON] = mapped_column(JSON, nullable=True)  # {"path": coverage_percent}
    summary: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    suite = relationship("TestSuite", backref="coverage_reports")

class MutationReport(BaseModel):
    __tablename__ = "mutation_reports"

    suite_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    mutation_score: Mapped[float] = mapped_column(Integer, nullable=False)  # percentage * 100
    details: Mapped[JSON] = mapped_column(JSON, nullable=True)  # per‑file mutant details
    summary: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    suite = relationship("TestSuite", backref="mutation_reports")

# Indexes for fast look‑ups
Index("ix_test_cases_suite_id", TestCase.suite_id)
Index("ix_test_runs_test_case_id", TestRun.test_case_id)
Index("ix_test_runs_execution_job_id", TestRun.execution_job_id)
Index("ix_test_execution_jobs_suite_id", TestExecutionJob.suite_id)
Index("ix_test_schedules_suite_id", TestSchedule.suite_id)
Index("ix_coverage_reports_suite_id", CoverageReport.suite_id)
Index("ix_mutation_reports_suite_id", MutationReport.suite_id)
