import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, description="Must be at least 8 characters.")
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    organization_name: str = Field(..., max_length=255)
    domain: str = Field(..., max_length=255, description="e.g., enterprise.com")

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: Optional[str] = None
    token_type: str = "bearer"
    mfa_required: bool = False
    organization_id: uuid.UUID
    challenge_token: Optional[str] = None
    message: Optional[str] = None

class MFAChallengeResponse(BaseModel):
    mfa_required: bool = True
    challenge_token: str
    message: str = "Multi-Factor Authentication code is required to complete login."

class MFALoginRequest(BaseModel):
    challenge_token: str
    code: str = Field(..., min_length=6, max_length=12, description="6-digit TOTP code or recovery code (up to 12 chars).")

class MFASetupResponse(BaseModel):
    totp_secret: str
    provisioning_uri: str

class MFAVerifyRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6)

class MFAEnrollConfirmResponse(BaseModel):
    success: bool = True
    backup_codes: List[str]

class PasswordChangeRequest(BaseModel):
    old_password: str
    new_password: str = Field(..., min_length=8)

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)

class RoleSummary(BaseModel):
    id: uuid.UUID
    name: str
    class Config:
        from_attributes = True

class UserResponse(BaseModel):
    id: uuid.UUID
    email: EmailStr
    first_name: str
    last_name: str
    organization_id: uuid.UUID
    is_active: bool
    mfa_enabled: bool
    roles: List[RoleSummary] = []

    class Config:
        from_attributes = True

class SessionResponse(BaseModel):
    id: uuid.UUID
    ip_address: str
    user_agent: str
    is_trusted_device: bool
    last_active_at: datetime
    expires_at: datetime

    class Config:
        from_attributes = True
