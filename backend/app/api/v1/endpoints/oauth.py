import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.logging import logger
from app.core.exceptions import ValidationException, UnauthenticatedException
from app.core.security import create_access_token, create_refresh_token
from app.models.auth import User, OAuthAccount, Organization, RefreshToken, UserSession, Role
from app.schemas.auth import TokenResponse

from app.core.config import settings
from app.core.database_init import clone_roles_for_organization
router = APIRouter(prefix="/oauth", tags=["External Identity Providers"])

# Simulates Provider authorization endpoints
PROVIDER_URLS = {
    "github": "https://github.com/login/oauth/authorize",
    "google": "https://accounts.google.com/o/oauth2/v2/auth",
    "microsoft": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
}

@router.get("/login/{provider}")
async def oauth_redirect_login(provider: str):
    """
    Redirects client browser to the identity provider SSO consent screen.
    """
    provider_clean = provider.lower()
    if provider_clean not in PROVIDER_URLS:
        raise ValidationException(f"Unsupported OAuth provider: {provider}")
        
    auth_base = PROVIDER_URLS[provider_clean]
    # Configure mock parameters for dev
    client_id = "mock_client_id_2026"
    redirect_uri = f"http://localhost:8000/api/v1/oauth/callback/{provider_clean}"
    
    auth_url = f"{auth_base}?client_id={client_id}&redirect_uri={redirect_uri}&response_type=code&scope=user:email"
    return RedirectResponse(url=auth_url)

@router.get("/callback/{provider}")
async def oauth_callback(
    provider: str,
    code: str,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db)
):
    """
    SSO Callback endpoint. Exchanges authorization codes for user profile claims.
    Maps details to a local database shadow user profile.
    """
    provider_clean = provider.lower()
    if provider_clean not in PROVIDER_URLS:
        raise ValidationException("Unsupported OAuth provider callback.")

    # 1. Exchange code (Mock profile resolve for offline validation)
    mock_email = f"oauth_{provider_clean}_user@aisep-enterprise.com"
    mock_first = f"SSO-{provider_clean.capitalize()}"
    mock_last = "User"
    mock_provider_uid = f"sso_uid_{provider_clean}_12345"

    logger.info(f"SSO: Callback authorization code received for provider {provider_clean}: {code}")

    # 2. Check if OAuth account is already registered
    q_oauth = select(OAuthAccount).where(
        OAuthAccount.provider == provider_clean,
        OAuthAccount.provider_user_id == mock_provider_uid
    )
    oauth_acc = (await db.execute(q_oauth)).scalar_one_or_none()

    if oauth_acc:
        user = oauth_acc.user
    else:
        # Check if email is already registered, if so associate account
        q_user = select(User).where(User.email == mock_email)
        user = (await db.execute(q_user)).scalar_one_or_none()
        
        if not user:
            # First create Organization if not exists
            q_org = select(Organization).where(Organization.domain == "aisep-enterprise.com")
            org = (await db.execute(q_org)).scalar_one_or_none()
            if not org:
                org = Organization(name="SSO Default Enterprise", domain="aisep-enterprise.com")
                db.add(org)
                await db.flush()
                await clone_roles_for_organization(db, org.id)

            # Create User
            user = User(
                organization_id=org.id,
                email=mock_email,
                password_hash="SSO_MANAGED_PASSWORD_PLACEHOLDER",
                first_name=mock_first,
                last_name=mock_last,
                is_active=True
            )
            # Map developer role
            q_role = select(Role).where(Role.name == "Developer", Role.organization_id == org.id)
            dev_role = (await db.execute(q_role)).scalar_one()
            user.roles.append(dev_role)

            db.add(user)
            await db.flush()

        # Create OAuth Linkage
        oauth_acc = OAuthAccount(
            user_id=user.id,
            provider=provider_clean,
            provider_user_id=mock_provider_uid
        )
        db.add(oauth_acc)
        await db.commit()

    # 3. Issue Session Tokens
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")

    # Fetch permissions
    from app.api.v1.endpoints.auth import get_user_permissions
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

    # Log new refresh token
    rf_token_obj = RefreshToken(
        user_id=user.id,
        token=refresh_token,
        expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    db.add(rf_token_obj)

    # Log active session
    session_obj = UserSession(
        user_id=user.id,
        ip_address=client_ip,
        user_agent=user_agent,
        expires_at=datetime.utcnow() + timedelta(hours=8)
    )
    db.add(session_obj)
    await db.commit()

    # Set refresh token cookie
    from app.api.v1.endpoints.auth import set_refresh_cookie
    set_refresh_cookie(response, refresh_token)
    return TokenResponse(access_token=access_token, organization_id=user.organization_id)
