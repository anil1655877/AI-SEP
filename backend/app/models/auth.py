import uuid
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Table, Column, JSON, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel, Base, GUID

# Many-to-many relationship association table for User-Teams mapping
user_teams = Table(
    "user_teams",
    Base.metadata,
    Column("user_id", GUID(), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("team_id", GUID(), ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True)
)

# Many-to-many relationship association table for Role-Permissions mapping
role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", GUID(), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", GUID(), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True)
)

# Many-to-many relationship association table for User-Roles mapping
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", GUID(), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", GUID(), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
)


class Organization(BaseModel):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    settings: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    users: Mapped[List["User"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    teams: Mapped[List["Team"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    roles: Mapped[List["Role"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    invitations: Mapped[List["Invitation"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    business_units: Mapped[List["BusinessUnit"]] = relationship(back_populates="organization", cascade="all, delete-orphan")
    custom_permissions: Mapped[List["CustomPermission"]] = relationship(back_populates="organization", cascade="all, delete-orphan")


class User(BaseModel):
    __tablename__ = "users"

    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Password expiration policies
    password_changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Account lockout attributes
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="users")
    roles: Mapped[List["Role"]] = relationship(secondary=user_roles, back_populates="users", lazy="selectin")
    teams: Mapped[List["Team"]] = relationship(secondary=user_teams, back_populates="members", lazy="selectin")
    sessions: Mapped[List["UserSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    refresh_tokens: Mapped[List["RefreshToken"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    mfa_secret: Mapped[Optional["MFASecret"]] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan", lazy="selectin")
    oauth_accounts: Mapped[List["OAuthAccount"]] = relationship(back_populates="user", cascade="all, delete-orphan", lazy="selectin")

    @property
    def mfa_enabled(self) -> bool:
        return self.mfa_secret.mfa_enabled if self.mfa_secret else False


class Team(BaseModel):
    __tablename__ = "teams"

    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="teams")
    department: Mapped[Optional["Department"]] = relationship(back_populates="teams")
    members: Mapped[List["User"]] = relationship(secondary=user_teams, back_populates="teams", lazy="selectin")


class Department(BaseModel):
    __tablename__ = "departments"

    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    teams: Mapped[List["Team"]] = relationship(back_populates="department")


class Role(BaseModel):
    __tablename__ = "roles"

    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="roles")
    users: Mapped[List["User"]] = relationship(secondary=user_roles, back_populates="roles", lazy="selectin")
    permissions: Mapped[List["Permission"]] = relationship(secondary=role_permissions, back_populates="roles", lazy="selectin")


class Permission(BaseModel):
    __tablename__ = "permissions"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    roles: Mapped[List["Role"]] = relationship(secondary=role_permissions, back_populates="permissions", lazy="selectin")
    groups: Mapped[List["PermissionGroup"]] = relationship(secondary="group_permissions", back_populates="permissions", lazy="selectin")

# Business Unit model
class BusinessUnit(BaseModel):
    __tablename__ = "business_units"

    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="business_units")

# SubTeam model
class SubTeam(BaseModel):
    __tablename__ = "sub_teams"

    team_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    team: Mapped["Team"] = relationship(backref="sub_teams")

# Permission Group model
class PermissionGroup(BaseModel):
    __tablename__ = "permission_groups"

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    permissions: Mapped[List["Permission"]] = relationship(secondary="group_permissions", back_populates="groups")

# Association table for PermissionGroup <-> Permission
group_permissions = Table(
    "group_permissions",
    Base.metadata,
    Column("group_id", GUID(), ForeignKey("permission_groups.id", ondelete="CASCADE"), primary_key=True),
    Column("permission_id", GUID(), ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True)
)

# Custom Permission model (extends base Permission with tenant-specific constraints)
class CustomPermission(BaseModel):
    __tablename__ = "custom_permissions"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)

    organization: Mapped["Organization"] = relationship(back_populates="custom_permissions")


class UserSession(BaseModel):
    __tablename__ = "sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    user_agent: Mapped[str] = mapped_column(String(512), nullable=False)
    is_trusted_device: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["User"] = relationship(back_populates="sessions")


class RefreshToken(BaseModel):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token: Mapped[str] = mapped_column(String(512), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    parent_token: Mapped[Optional[str]] = mapped_column(String(512), nullable=True) # for rotation history

    user: Mapped["User"] = relationship(back_populates="refresh_tokens")


class LoginHistory(BaseModel):
    __tablename__ = "login_history"

    user_email: Mapped[str] = mapped_column(String(255), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    user_agent: Mapped[str] = mapped_column(String(512), nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False)
    details: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class PasswordHistory(BaseModel):
    __tablename__ = "password_history"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)


class MFASecret(BaseModel):
    __tablename__ = "mfa_secrets"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    totp_secret: Mapped[str] = mapped_column(String(255), nullable=False)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    backup_codes: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False) # JSON list containing hashed recovery codes

    user: Mapped["User"] = relationship(back_populates="mfa_secret")


class Invitation(BaseModel):
    __tablename__ = "invitations"

    organization_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    token: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    invited_by: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    organization: Mapped["Organization"] = relationship(back_populates="invitations")


class OAuthAccount(BaseModel):
    __tablename__ = "oauth_accounts"

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False) # e.g. 'github', 'google'
    provider_user_id: Mapped[str] = mapped_column(String(255), nullable=False)
    access_token: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True) # encrypted
    refresh_token: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True) # encrypted
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="oauth_accounts", lazy="selectin")
