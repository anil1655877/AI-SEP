import uuid
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, JSON, Index, Boolean
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.models.base import BaseModel, Base, GUID

if TYPE_CHECKING:
    from app.models.agile import Repository, Project

class Pipeline(BaseModel):
    __tablename__ = "pipelines"
    __test__ = False

    repository_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    yaml_config: Mapped[str] = mapped_column(String, nullable=False)  # YAML string configuration
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    repository = relationship("Repository", backref="pipelines")
    created_by = relationship("User", backref="created_pipelines")
    runs: Mapped[List["PipelineRun"]] = relationship(back_populates="pipeline", cascade="all, delete-orphan")

class PipelineRun(BaseModel):
    __tablename__ = "pipeline_runs"
    __test__ = False

    pipeline_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("pipelines.id", ondelete="CASCADE"), nullable=False)
    commit_sha: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    branch: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="queued", nullable=False)  # queued, running, success, failed, cancelled
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    logs: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    trigger_type: Mapped[str] = mapped_column(String(50), default="manual", nullable=False)  # manual, push, pr, schedule
    dora_lead_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # lead time from commit to deploy

    pipeline = relationship("Pipeline", back_populates="runs")
    stages: Mapped[List["PipelineStage"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    deployments: Mapped[List["Deployment"]] = relationship(back_populates="run", cascade="all, delete-orphan")

class PipelineStage(BaseModel):
    __tablename__ = "pipeline_stages"
    __test__ = False

    run_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("pipeline_runs.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)  # e.g., Build, Test, Security, Deploy
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)  # pending, running, success, failed, skipped
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    run = relationship("PipelineRun", back_populates="stages")
    jobs: Mapped[List["PipelineJob"]] = relationship(back_populates="stage", cascade="all, delete-orphan")

class PipelineJob(BaseModel):
    __tablename__ = "pipeline_jobs"
    __test__ = False

    stage_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("pipeline_stages.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    logs: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    stage = relationship("PipelineStage", back_populates="jobs")

class Environment(BaseModel):
    __tablename__ = "environments"
    __test__ = False

    name: Mapped[str] = mapped_column(String(100), nullable=False)  # Development, QA, UAT, Staging, Production
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    variables: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    secrets: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    project = relationship("Project", backref="environments")

class Deployment(BaseModel):
    __tablename__ = "deployments"
    __test__ = False

    run_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("pipeline_runs.id", ondelete="CASCADE"), nullable=False)
    environment_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("environments.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="running", nullable=False)  # running, success, failed, rolled_back
    strategy: Mapped[str] = mapped_column(String(50), default="rolling", nullable=False)  # rolling, blue-green, canary, recreate
    version: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    run = relationship("PipelineRun", back_populates="deployments")
    environment = relationship("Environment", backref="deployments")

class Release(BaseModel):
    __tablename__ = "releases"
    __test__ = False

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str] = mapped_column(String(100), nullable=False)
    release_notes: Mapped[Optional[str]] = mapped_column(String(4096), nullable=True)
    change_log: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="draft", nullable=False)  # draft, approved, released, rolled_back
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

# Indexes for performance
Index("ix_pipelines_repository_id", Pipeline.repository_id)
Index("ix_pipeline_runs_pipeline_id", PipelineRun.pipeline_id)
Index("ix_pipeline_stages_run_id", PipelineStage.run_id)
Index("ix_pipeline_jobs_stage_id", PipelineJob.stage_id)
Index("ix_deployments_run_id", Deployment.run_id)
Index("ix_deployments_environment_id", Deployment.environment_id)
