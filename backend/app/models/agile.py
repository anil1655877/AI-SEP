# Agile models for Phase 7

"""SQLAlchemy models for the Agile Project Management domain.
All models inherit from BaseModel which provides audit fields,
soft‑delete, optimistic locking, and tenant isolation.
"""

import uuid
from datetime import datetime
from typing import List, Optional, TYPE_CHECKING

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Table, Integer, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel, Base, GUID
from app.models.auth import Team as AuthTeam

if TYPE_CHECKING:
    from app.models.testing import TestSuite

# Alias AuthTeam as Team for Agile relationships
Team = AuthTeam

# Association tables -------------------------------------------------------

# Many‑to‑many: Project ↔ Team (project members)
project_teams = Table(
    "project_teams",
    Base.metadata,
    Column("project_id", GUID(), ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("team_id", GUID(), ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True),
    Index("ix_project_teams_project_id", "project_id"),
    Index("ix_project_teams_team_id", "team_id"),
)

# Many‑to‑many: Issue ↔ Label
issue_labels = Table(
    "issue_labels",
    Base.metadata,
    Column("issue_id", GUID(), ForeignKey("issues.id", ondelete="CASCADE"), primary_key=True),
    Column("label_id", GUID(), ForeignKey("labels.id", ondelete="CASCADE"), primary_key=True),
)

# Many‑to‑many: Issue ↔ Tag (simple key/value tags)
issue_tags = Table(
    "issue_tags",
    Base.metadata,
    Column("issue_id", GUID(), ForeignKey("issues.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", GUID(), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)

# -----------------------------------------------------------------------

class Portfolio(BaseModel):
    __tablename__ = "portfolios"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)

    organization: Mapped["Organization"] = relationship(backref="portfolios")
    programs: Mapped[List["Program"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")

class Program(BaseModel):
    __tablename__ = "programs"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    portfolio_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False)

    portfolio: Mapped["Portfolio"] = relationship(back_populates="programs")
    projects: Mapped[List["Project"]] = relationship(back_populates="program", cascade="all, delete-orphan")

class Project(BaseModel):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    program_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("programs.id", ondelete="CASCADE"), nullable=False)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="planned", nullable=False)

    program: Mapped["Program"] = relationship(back_populates="projects")
    teams: Mapped[List["Team"]] = relationship(secondary=project_teams, backref="projects")
    backlogs: Mapped[List["Backlog"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    sprints: Mapped[List["Sprint"]] = relationship(back_populates="project", cascade="all, delete-orphan")

# Duplicate Team model removed; using Team defined in auth module.

class Backlog(BaseModel):
    __tablename__ = "backlogs"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="backlogs")
    items: Mapped[List["Issue"]] = relationship(back_populates="backlog", cascade="all, delete-orphan")

class Sprint(BaseModel):
    __tablename__ = "sprints"

    project_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    goal: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="sprints")
    issues: Mapped[List["Issue"]] = relationship(back_populates="sprint", cascade="all, delete-orphan")

class Issue(BaseModel):
    __tablename__ = "issues"

    backlog_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("backlogs.id", ondelete="SET NULL"), nullable=True)
    sprint_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("sprints.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # Epic, Feature, Story, Task, Bug, Spike, Improvement
    status: Mapped[str] = mapped_column(String(50), default="open", nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reporter_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    estimate_hours: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    remaining_hours: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    backlog: Mapped[Optional["Backlog"]] = relationship(back_populates="items")
    sprint: Mapped[Optional["Sprint"]] = relationship(back_populates="issues")
    assignee: Mapped[Optional["User"]] = relationship("User", foreign_keys=[assignee_id])
    reporter: Mapped["User"] = relationship("User", foreign_keys=[reporter_id])
    labels: Mapped[List["Label"]] = relationship(secondary=issue_labels, back_populates="issues")
    tags: Mapped[List["Tag"]] = relationship(secondary=issue_tags, back_populates="issues")
    comments: Mapped[List["Comment"]] = relationship(back_populates="issue", cascade="all, delete-orphan")
    attachments: Mapped[List["Attachment"]] = relationship(back_populates="issue", cascade="all, delete-orphan")

class Label(BaseModel):
    __tablename__ = "labels"

    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    color: Mapped[Optional[str]] = mapped_column(String(7), nullable=True)  # HEX color code

    issues: Mapped[List["Issue"]] = relationship(secondary=issue_labels, back_populates="labels")

class Tag(BaseModel):
    __tablename__ = "tags"

    key: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[str] = mapped_column(String(255), nullable=False)

    issues: Mapped[List["Issue"]] = relationship(secondary=issue_tags, back_populates="tags")

class Comment(BaseModel):
    __tablename__ = "comments"

    issue_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False)
    author_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content: Mapped[str] = mapped_column(String(4096), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    issue: Mapped["Issue"] = relationship(back_populates="comments")
    author: Mapped["User"] = relationship("User")

class Attachment(BaseModel):
    __tablename__ = "attachments"

    issue_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("issues.id", ondelete="CASCADE"), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    issue: Mapped["Issue"] = relationship(back_populates="attachments")
    uploaded_by: Mapped[Optional["User"]] = relationship("User")

class Repository(BaseModel):
    __tablename__ = "repositories"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    project_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)

    project = relationship("Project", backref="repositories")
    test_suites: Mapped[List["TestSuite"]] = relationship(back_populates="repository", cascade="all, delete-orphan")

# Indexes for searchability ------------------------------------------------
Index("ix_issues_title", Issue.title)
Index("ix_issues_type", Issue.type)
Index("ix_issues_status", Issue.status)
Index("ix_issues_priority", Issue.priority)
Index("ix_projects_name", Project.name)
Index("ix_sprints_name", Sprint.name)
Index("ix_repositories_project_id", Repository.project_id)
