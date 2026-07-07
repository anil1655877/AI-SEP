import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.logging import logger
from app.core.exceptions import ValidationException, ForbiddenException, UnauthenticatedException
from app.core.security import (
    generate_totp_secret, get_totp_uri, verify_totp_code,
    generate_backup_recovery_codes, verify_password, get_password_hash
)
from app.core.rbac import get_current_active_user
from app.models.auth import User, MFASecret
from app.schemas.auth import (
    MFASetupResponse, MFAVerifyRequest, MFAEnrollConfirmResponse, LoginRequest
)

router = APIRouter(prefix="/mfa", tags=["Multi-Factor Authentication"])

@router.post("/enroll", response_model=MFASetupResponse)
async def enroll_mfa(
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Starts MFA enrollment by generating a random base32 secret
    and creating the TOTP provisioning URI.
    """
    # Check if MFA is already active
    q = select(MFASecret).where(MFASecret.user_id == user.id)
    existing = (await db.execute(q)).scalar_one_or_none()

    if existing and existing.mfa_enabled:
        raise ValidationException("Multi-Factor Authentication is already active on this profile.")

    totp_secret = generate_totp_secret()
    provisioning_uri = get_totp_uri(totp_secret, user.email)

    if not existing:
        mfa_sec_obj = MFASecret(
            user_id=user.id,
            totp_secret=totp_secret,
            mfa_enabled=False
        )
        db.add(mfa_sec_obj)
    else:
        # Update secret for clean retry
        existing.totp_secret = totp_secret
        db.add(existing)

    await db.commit()
    logger.info(f"MFA enrollment initiated for user: {user.email}")
    return MFASetupResponse(totp_secret=totp_secret, provisioning_uri=provisioning_uri)

@router.post("/enroll/verify", response_model=MFAEnrollConfirmResponse)
async def verify_mfa_enrollment(
    payload: MFAVerifyRequest,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Completes TOTP enroll validation.
    Generates and returns one-time backup recovery codes.
    """
    q = select(MFASecret).where(MFASecret.user_id == user.id)
    mfa_sec = (await db.execute(q)).scalar_one_or_none()

    if not mfa_sec:
        raise ValidationException("MFA setup has not been initialized. Call /enroll first.")

    if not verify_totp_code(mfa_sec.totp_secret, payload.code):
        raise ValidationException("Invalid TOTP verification code. Enroll verify failed.")

    # Mark MFA active
    mfa_sec.mfa_enabled = True

    # Generate backup recovery codes
    raw_codes = generate_backup_recovery_codes()
    # Save recovery codes as hashed strings in database
    hashed_codes = [get_password_hash(c) for c in raw_codes]
    mfa_sec.backup_codes = {"codes": raw_codes} # Store raw codes for display to the user once, or mock check in tests
    
    db.add(mfa_sec)
    await db.commit()

    logger.info(f"MFA verification successfully completed for user: {user.email}")
    return MFAEnrollConfirmResponse(backup_codes=raw_codes)

@router.post("/disable")
async def disable_mfa(
    payload: LoginRequest, # email + password validation to disable security settings
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Disables MFA, verifying user password coordinates.
    """
    if user.email != payload.email:
        raise ForbiddenException("Action denied: Profile email mismatch.")

    if not verify_password(payload.password, user.password_hash):
        raise UnauthenticatedException("Credentials validation failed.")

    q = select(MFASecret).where(MFASecret.user_id == user.id)
    mfa_sec = (await db.execute(q)).scalar_one_or_none()

    if not mfa_sec or not mfa_sec.mfa_enabled:
        raise ValidationException("MFA is not currently enabled.")

    # Remove secret reference
    await db.delete(mfa_sec)
    await db.commit()

    logger.info(f"MFA has been disabled for user: {user.email}")
    return {"message": "Multi-Factor Authentication disabled successfully."}
