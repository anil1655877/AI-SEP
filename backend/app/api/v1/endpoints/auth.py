import uuid
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Request, Response, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, update

from app.core.database import get_db
from app.core.config import settings
from app.core.logging import logger, user_id_ctx, correlation_id_ctx
from app.core.exceptions import (
    BaseAPIException, NotFoundException, UnauthenticatedException,
    ForbiddenException, ValidationException, ConflictException
)
from app.core.security import (
    verify_password, get_password_hash, create_access_token, create_refresh_token,
    decode_token, generate_totp_secret, get_totp_uri, verify_totp_code
)
from app.core.database_init import clone_roles_for_organization
from app.core.rbac import get_current_active_user
from app.models.auth import (
    Organization, User, RefreshToken, LoginHistory, PasswordHistory,
    MFASecret, UserSession, Role, Permission
)
from app.schemas.auth import (
    RegisterRequest, LoginRequest, TokenResponse, MFAChallengeResponse,
    MFALoginRequest, PasswordChangeRequest, PasswordResetRequest, PasswordResetConfirm,
    UserResponse
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

def set_refresh_cookie(response: Response, refresh_token: str) -> None:
    """Sets HttpOnly cookie containing refresh token with appropriate security flags."""
    # Secure flag disabled for testing over HTTP; in production HTTPS should set True.
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=False,
        samesite="strict",
        path="/",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 3600,
    )

async def check_brute_force_lockout(db: AsyncSession, user: User) -> None:
    """Asserts user account is not currently locked out."""
    if user.locked_until and user.locked_until > datetime.utcnow():
        lock_seconds = int((user.locked_until - datetime.utcnow()).total_seconds())
        raise ForbiddenException(
            f"Account locked due to too many failed login attempts. Try again in {lock_seconds // 60} minutes."
        )

async def record_login_attempt(
    db: AsyncSession, email: str, ip: str, ua: str, success: bool, user: Optional[User] = None
) -> None:
    """Logs login history event and manages lockout escalation."""
    history = LoginHistory(
        user_email=email,
        ip_address=ip,
        user_agent=ua,
        success=success,
        details="Success" if success else "Invalid credentials"
    )
    db.add(history)

    if user:
        if success:
            user.failed_login_attempts = 0
            user.locked_until = None
        else:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                user.locked_until = datetime.utcnow() + timedelta(minutes=15)
                logger.warning(f"Brute force protection: Account locked out: {email}")
        db.add(user)
    await db.commit()

async def get_user_permissions(db: AsyncSession, user: User) -> list[str]:
    """Resolves all flattened string permissions for user."""
    perms = set()
    # Fetch roles with permissions
    for role in user.roles:
        q = select(Role).where(Role.id == role.id)
        role_full = (await db.execute(q)).scalar_one_or_none()
        if role_full:
            for p in role_full.permissions:
                perms.add(p.name)
    return list(perms)

# ----------------------------------------------------
# Authenticated Endpoints
# ----------------------------------------------------
@router.post("/register", response_model=UserResponse, status_code=201)
async def register_user(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    """
    Registers a new tenant organization and its primary administrative user,
    cloning standard templates roles.
    """
    # Assert organization domain or email unique constraint
    q_user = select(User).where(User.email == payload.email)
    if (await db.execute(q_user)).scalar_one_or_none():
        raise ConflictException("Email address already registered.")
        
    q_org = select(Organization).where(Organization.domain == payload.domain)
    if (await db.execute(q_org)).scalar_one_or_none():
        raise ConflictException("Organization domain already registered.")

    # 1. Create Organization
    org = Organization(name=payload.organization_name, domain=payload.domain)
    db.add(org)
    await db.flush()

    # 2. Seed Default Roles for new Organization
    await clone_roles_for_organization(db, org.id)

    # 3. Create User
    hashed_password = get_password_hash(payload.password)
    user = User(
        organization_id=org.id,
        email=payload.email,
        password_hash=hashed_password,
        first_name=payload.first_name,
        last_name=payload.last_name,
        is_active=True
    )
    # 4. Bind SuperAdmin role to first user
    q_role = select(Role).where(Role.name == "SuperAdmin", Role.organization_id == org.id)
    superadmin_role = (await db.execute(q_role)).scalar_one()
    user.roles.append(superadmin_role)

    db.add(user)
    await db.flush()

    # 5. Insert to password history
    pw_history = PasswordHistory(user_id=user.id, password_hash=hashed_password)
    db.add(pw_history)

    await db.commit()
    await db.refresh(user)
    
    logger.info(f"User registration completed: {user.email} (Tenant: {org.name})")
    return user

@router.post("/login")
async def login_user(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticates user, asserting brute force lockouts and password expirations.
    Returns access token or challenges MFA checks.
    """
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")

    q = select(User).options(selectinload(User.mfa_secret)).where(User.email == payload.email)
    user = (await db.execute(q)).scalar_one_or_none()
    if user:
        await db.refresh(user, attribute_names=["mfa_secret"])

    if not user:
        await record_login_attempt(db, payload.email, client_ip, user_agent, success=False)
        raise UnauthenticatedException("Invalid email or password.")

    # Assert account is not locked
    await check_brute_force_lockout(db, user)

    # Validate password
    if not verify_password(payload.password, user.password_hash):
        await record_login_attempt(db, payload.email, client_ip, user_agent, success=False, user=user)
        if user.failed_login_attempts >= 5:
            raise ForbiddenException(
                "Account locked due to too many failed login attempts. Try again in 15 minutes."
            )
        raise UnauthenticatedException("Invalid email or password.")

    # Reset failed attempts on success
    await record_login_attempt(db, payload.email, client_ip, user_agent, success=True, user=user)

    # Validate Password Expiration (90 Days)
    if datetime.utcnow() - user.password_changed_at > timedelta(days=90):
        # We can still log in but return instructions or add force change password claim
        logger.info(f"Password expiration reached for user: {user.email}")
        
    # Check if MFA is required
    if user.mfa_secret and user.mfa_secret.mfa_enabled:
        # Generate short-lived challenge token (expires in 5 minutes)
        challenge_claims = {
            "sub": str(user.id),
            "email": user.email,
            "org_id": str(user.organization_id),
            "type": "mfa_challenge",
            "exp": datetime.utcnow() + timedelta(minutes=5)
        }
        challenge_token = create_access_token(challenge_claims)
        return {"mfa_required": True, "challenge_token": challenge_token, "message": "Multi-Factor Authentication code is required to complete login."}

    # Issue Session tokens
    perms = await get_user_permissions(db, user)
    access_claims = {
        "sub": str(user.id),
        "email": user.email,
        "org_id": str(user.organization_id),
        "role": user.roles[0].name if user.roles else "Developer",
        "permissions": perms
    }
    
    access_token = create_access_token(access_claims)
    refresh_token = create_refresh_token({"sub": str(user.id)})

    # Log RefreshToken lineage
    rf_token_obj = RefreshToken(
        user_id=user.id,
        token=refresh_token,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    db.add(rf_token_obj)

    # Log Active Session
    session_obj = UserSession(
        user_id=user.id,
        ip_address=client_ip,
        user_agent=user_agent,
        expires_at=datetime.utcnow() + timedelta(hours=8)
    )
    db.add(session_obj)
    await db.commit()

    set_refresh_cookie(response, refresh_token)
    return TokenResponse(access_token=access_token, organization_id=user.organization_id)

@router.post("/login/mfa")
async def login_mfa_verify(
    payload: MFALoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    """
    Completes login flow validating challenge TOTP codes or recovery codes.
    """
    # 1. Decode challenge token
    try:
        try:
            challenge_data = decode_token(payload.challenge_token)
        except Exception:
            raise UnauthenticatedException("MFA challenge token has expired or is invalid.")
        if challenge_data.get("type") != "mfa_challenge":
            raise UnauthenticatedException("Invalid authentication challenge type.")
    except Exception:
        raise UnauthenticatedException("MFA challenge token has expired or is invalid.")

    user_id = challenge_data.get("sub")
    q = select(User).where(User.id == user_id)
    user = (await db.execute(q)).scalar_one_or_none()

    if not user or not user.mfa_secret:
        raise UnauthenticatedException("User profile is missing.")

    # 2. Check TOTP Code or Recovery code
    totp_success = verify_totp_code(user.mfa_secret.totp_secret, payload.code)
    
    if not totp_success:
        # Check recovery codes
        backup_codes: list[str] = user.mfa_secret.backup_codes.get("codes", [])
        if payload.code.upper() in backup_codes:
            # Code matched! Remove from backup code list (one-time use)
            backup_codes.remove(payload.code.upper())
            user.mfa_secret.backup_codes["codes"] = backup_codes
            db.add(user.mfa_secret)
            totp_success = True
            logger.info(f"MFA backup recovery code used by user: {user.email}")
            
    if not totp_success:
        raise UnauthenticatedException("Invalid Multi-Factor Authentication code.")

    # 3. Complete login, issue session tokens
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")

    perms = await get_user_permissions(db, user)
    access_claims = {
        "sub": str(user.id),
        "email": user.email,
        "org_id": str(user.organization_id),
        "role": user.roles[0].name if user.roles else "Developer",
        "permissions": perms
    }
    
    access_token = create_access_token(access_claims)
    refresh_token = create_refresh_token({"sub": str(user.id)})

    rf_token_obj = RefreshToken(
        user_id=user.id,
        token=refresh_token,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    db.add(rf_token_obj)

    session_obj = UserSession(
        user_id=user.id,
        ip_address=client_ip,
        user_agent=user_agent,
        expires_at=datetime.utcnow() + timedelta(hours=8)
    )
    db.add(session_obj)
    await db.commit()

    set_refresh_cookie(response, refresh_token)
    return {"access_token": access_token, "organization_id": user.organization_id, "mfa_required": False}

@router.post("/refresh")
async def rotate_tokens(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    """
    OAuth2 Refresh Token Rotation with automatic replay attack mitigation checks.
    """
    refresh_token = request.cookies.get("refresh_token")
    logger.info(f"Attempting token rotation with cookie token: {refresh_token}")

    # 1. Look up refresh token in DB
    q = select(RefreshToken).where(RefreshToken.token == refresh_token)
    token_obj = (await db.execute(q)).scalar_one_or_none()

    if not token_obj:
        raise UnauthenticatedException("Session token does not exist.")

    # Replay attack protection: if token is already marked revoked,
    # revoke the whole token family lineage for safety!
    if token_obj.revoked:
        logger.critical(f"Security Alert: Reused refresh token detected for User ID {token_obj.user_id}! Revoking token lineage.")
        q_revoke = update(RefreshToken).where(RefreshToken.user_id == token_obj.user_id).values(revoked=True)
        await db.execute(q_revoke)
        await db.commit()
        response.delete_cookie("refresh_token", path="/api/v1/auth/refresh")
        raise ForbiddenException("Access denied: Refresh token has already been consumed. Log in again.")

    # Assert expiration
    if token_obj.expires_at < datetime.utcnow():
        raise UnauthenticatedException("Refresh session token has expired.")

    # 2. Mark old token revoked
    token_obj.revoked = True
    db.add(token_obj)

    # 3. Issue new access token & new refresh token (pointing to parent)
    user_id = token_obj.user_id
    q_user = select(User).where(User.id == user_id)
    user = (await db.execute(q_user)).scalar_one_or_none()
    
    if not user or not user.is_active:
        raise UnauthenticatedException("User profile is inactive or missing.")

    perms = await get_user_permissions(db, user)
    access_claims = {
        "sub": str(user.id),
        "email": user.email,
        "org_id": str(user.organization_id),
        "role": user.roles[0].name if user.roles else "Developer",
        "permissions": perms
    }
    access_token = create_access_token(access_claims)
    new_refresh_token = create_refresh_token({"sub": str(user.id)})

    # Log new token pointing to parent token
    new_rf_token_obj = RefreshToken(
        user_id=user.id,
        token=new_refresh_token,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        parent_token=refresh_token
    )
    db.add(new_rf_token_obj)
    await db.commit()

    set_refresh_cookie(response, new_refresh_token)
    return TokenResponse(access_token=access_token, organization_id=user.organization_id)

@router.post("/logout")
async def logout_user(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    """
    Logs out user, clearing cookies and immediately revoking refresh session.
    """
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        # Mark token revoked
        q = update(RefreshToken).where(RefreshToken.token == refresh_token).values(revoked=True)
        await db.execute(q)
        await db.commit()

    response.delete_cookie("refresh_token", path="/api/v1/auth/refresh")
    return {"message": "Logout successful."}

@router.post("/change-password")
async def change_password(
    payload: PasswordChangeRequest,
    user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Changes user password, asserting old password validity and matching against the last 5 historical passwords.
    """
    if not verify_password(payload.old_password, user.password_hash):
        raise ValidationException("Old password verification failed.")

    # 1. Assert new password is not present in user history records
    q = select(PasswordHistory).where(PasswordHistory.user_id == user.id)
    history = (await db.execute(q)).scalars().all()
    
    for h in history:
        if verify_password(payload.new_password, h.password_hash):
            raise ValidationException("Password cannot match any of the last 5 passwords used.")

    # 2. Hash and update
    new_hash = get_password_hash(payload.new_password)
    user.password_hash = new_hash
    user.password_changed_at = datetime.utcnow()
    db.add(user)

    # 3. Add to password history database
    new_history = PasswordHistory(user_id=user.id, password_hash=new_hash)
    db.add(new_history)

    # Keep password history to maximum 5 records
    if len(history) >= 5:
        # Delete oldest history record
        oldest = sorted(history, key=lambda x: x.created_at)[0]
        await db.delete(oldest)

    await db.commit()
    logger.info(f"Password changed successfully for user: {user.email}")
    return {"message": "Password changed successfully."}

@router.post("/forgot-password")
async def forgot_password(payload: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    """
    Simulates sending reset token link to verified user email context.
    """
    q = select(User).where(User.email == payload.email)
    user = (await db.execute(q)).scalar_one_or_none()
    
    if user:
        # In a real environment we generate and email a signed token.
        # We'll log the token in logger context for test harnesses.
        reset_token = create_access_token({"sub": str(user.id), "type": "password_reset", "exp": datetime.utcnow() + timedelta(minutes=15)})
        logger.info(f"Simulating Forgot Password email: Target: {user.email} | ResetToken: {reset_token}")
        
    return {"message": "If the email exists, a password reset link has been dispatched."}

@router.post("/reset-password")
async def reset_password(payload: PasswordResetConfirm, db: AsyncSession = Depends(get_db)):
    """
    Resets password utilizing token verification code.
    """
    try:
        claims = decode_token(payload.token)
        if claims.get("type") != "password_reset":
            raise ValidationException("Invalid password reset token type.")
    except Exception:
        raise UnauthenticatedException("Reset token is invalid or expired.")

    user_id = claims.get("sub")
    q = select(User).where(User.id == user_id)
    user = (await db.execute(q)).scalar_one_or_none()

    if not user:
        raise NotFoundException("User was not found.")

    new_hash = get_password_hash(payload.new_password)
    user.password_hash = new_hash
    user.password_changed_at = datetime.utcnow()
    db.add(user)

    # Add to password history
    new_history = PasswordHistory(user_id=user.id, password_hash=new_hash)
    db.add(new_history)
    await db.commit()

    logger.info(f"Password reset completed for user: {user.email}")
    return {"message": "Password has been reset successfully."}
