import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database_init import seed_database_defaults
from app.models.auth import User, Organization, Role, Permission, RefreshToken, UserSession, MFASecret
from app.core.security import get_password_hash, verify_password, create_access_token

pytestmark = pytest.mark.asyncio

@pytest.fixture(autouse=True)
async def seed_data(db_session: AsyncSession):
    """Seed base permissions before running tests."""
    await seed_database_defaults(db_session)

async def test_user_registration_and_tenant_creation(client: AsyncClient, db_session: AsyncSession):
    """Asserts registration creates user, organization, and template roles."""
    payload = {
        "email": "owner@acme.com",
        "password": "SecurePassword123!",
        "first_name": "Acme",
        "last_name": "Admin",
        "organization_name": "Acme Corp",
        "domain": "acme.com"
    }
    
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "owner@acme.com"
    assert data["is_active"] is True

    # Assert database structures
    q_org = select(Organization).where(Organization.domain == "acme.com")
    org = (await db_session.execute(q_org)).scalar_one_or_none()
    assert org is not None
    assert org.name == "Acme Corp"

    # Assert cloned roles
    q_roles = select(Role).where(Role.organization_id == org.id)
    roles = (await db_session.execute(q_roles)).scalars().all()
    assert len(roles) == 6  # SuperAdmin, OrgAdmin, ProjectManager, Developer, QA Engineer, DevOps

async def test_user_login_flow(client: AsyncClient, db_session: AsyncSession):
    """Asserts login validations, JWT issuance, and brute force lockout triggers."""
    # 1. Register User
    reg_payload = {
        "email": "user@acme.com",
        "password": "SecurePassword123!",
        "first_name": "John",
        "last_name": "Doe",
        "organization_name": "Acme Corp 2",
        "domain": "acme2.com"
    }
    await client.post("/api/v1/auth/register", json=reg_payload)

    # 2. Login successfully
    login_payload = {"email": "user@acme.com", "password": "SecurePassword123!"}
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["mfa_required"] is False

    # 3. Failed login increments attempts
    bad_login_payload = {"email": "user@acme.com", "password": "wrong_password"}
    for _ in range(4):
        resp = await client.post("/api/v1/auth/login", json=bad_login_payload)
        assert resp.status_code == 401

    # 5th attempt triggers lockout
    resp_lock = await client.post("/api/v1/auth/login", json=bad_login_payload)
    assert resp_lock.status_code == 403
    assert "locked due to too many failed login attempts" in resp_lock.json()["error"]["message"]

async def test_refresh_token_rotation_and_replay_protection(client: AsyncClient, db_session: AsyncSession):
    """Asserts refresh token rotation and immediate invalidation on replay attempts."""
    # 1. Register and Login
    reg_payload = {
        "email": "rotation@acme.com",
        "password": "SecurePassword123!",
        "first_name": "Rotate",
        "last_name": "Token",
        "organization_name": "Rotate Org",
        "domain": "rotate.com"
    }
    await client.post("/api/v1/auth/register", json=reg_payload)
    login_payload = {"email": "rotation@acme.com", "password": "SecurePassword123!"}
    
    # Capture Set-Cookie headers
    response = await client.post("/api/v1/auth/login", json=login_payload)
    assert response.status_code == 200
    cookies = response.cookies
    assert "refresh_token" in cookies

    # 2. Perform refresh rotation
    resp_rotate = await client.post("/api/v1/auth/refresh", cookies=cookies)
    assert resp_rotate.status_code == 200
    data_rotate = resp_rotate.json()
    assert "access_token" in data_rotate
    new_cookies = resp_rotate.cookies
    assert "refresh_token" in new_cookies
    assert new_cookies["refresh_token"] != cookies["refresh_token"]

    # 3. Replay attack: try utilizing the old refresh token again
    resp_replay = await client.post("/api/v1/auth/refresh", cookies=cookies)
    assert resp_replay.status_code == 403
    assert "Refresh token has already been consumed" in resp_replay.json()["error"]["message"]

async def test_password_change_and_history_limits(client: AsyncClient, db_session: AsyncSession):
    """Asserts password change prevents reuse of recent history passwords."""
    reg_payload = {
        "email": "pw@acme.com",
        "password": "SecurePassword123!",
        "first_name": "Pass",
        "last_name": "Word",
        "organization_name": "PW Org",
        "domain": "pw.com"
    }
    await client.post("/api/v1/auth/register", json=reg_payload)

    # Login to get access token
    login_payload = {"email": "pw@acme.com", "password": "SecurePassword123!"}
    res_login = await client.post("/api/v1/auth/login", json=login_payload)
    token = res_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Change password
    change_payload = {
        "old_password": "SecurePassword123!",
        "new_password": "NewSecurePassword123!"
    }
    resp_change = await client.post("/api/v1/auth/change-password", json=change_payload, headers=headers)
    assert resp_change.status_code == 200

    # Try changing back to the historical password (should fail history validation check)
    fail_change_payload = {
        "old_password": "NewSecurePassword123!",
        "new_password": "SecurePassword123!"
    }
    resp_fail = await client.post("/api/v1/auth/change-password", json=fail_change_payload, headers=headers)
    assert resp_fail.status_code == 422
    assert "cannot match any of the last 5 passwords" in resp_fail.json()["error"]["message"]

async def test_mfa_enrollment_and_challenge_login(client: AsyncClient, db_session: AsyncSession):
    """Asserts TOTP setup, verify, and subsequent login MFA challenge blocks."""
    # 1. Register and Login
    reg_payload = {
        "email": "mfa@acme.com",
        "password": "SecurePassword123!",
        "first_name": "MFA",
        "last_name": "User",
        "organization_name": "MFA Org",
        "domain": "mfa.com"
    }
    await client.post("/api/v1/auth/register", json=reg_payload)
    login_payload = {"email": "mfa@acme.com", "password": "SecurePassword123!"}
    res_login = await client.post("/api/v1/auth/login", json=login_payload)
    token = res_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Enroll TOTP
    res_enroll = await client.post("/api/v1/mfa/enroll", headers=headers)
    assert res_enroll.status_code == 200
    enroll_data = res_enroll.json()
    assert "totp_secret" in enroll_data
    secret = enroll_data["totp_secret"]

    # Calculate valid TOTP token for validation
    import pyotp
    totp = pyotp.totp.TOTP(secret)
    valid_code = totp.now()

    # Verify enroll
    res_verify = await client.post("/api/v1/mfa/enroll/verify", json={"code": valid_code}, headers=headers)
    assert res_verify.status_code == 200
    verify_data = res_verify.json()
    assert "backup_codes" in verify_data
    backup_codes = verify_data["backup_codes"]
    assert len(backup_codes) == 8

    # 3. Next Login yields MFA challenge token
    res_login2 = await client.post("/api/v1/auth/login", json=login_payload)
    assert res_login2.status_code == 200
    login2_data = res_login2.json()
    assert login2_data["mfa_required"] is True
    challenge_token = login2_data["challenge_token"]

    # Verify with backup code
    res_mfa_login = await client.post(
        "/api/v1/auth/login/mfa",
        json={"challenge_token": challenge_token, "code": backup_codes[0]}
    )
    assert res_mfa_login.status_code == 200
    mfa_login_data = res_mfa_login.json()
    assert "access_token" in mfa_login_data
    assert mfa_login_data["mfa_required"] is False

async def test_session_management_and_remote_revocation(client: AsyncClient, db_session: AsyncSession):
    """Asserts session lists and remote logout mappings."""
    reg_payload = {
        "email": "session@acme.com",
        "password": "SecurePassword123!",
        "first_name": "Session",
        "last_name": "Admin",
        "organization_name": "Session Org",
        "domain": "session.com"
    }
    await client.post("/api/v1/auth/register", json=reg_payload)
    login_payload = {"email": "session@acme.com", "password": "SecurePassword123!"}
    
    # Create two sessions by logging in twice
    res1 = await client.post("/api/v1/auth/login", json=login_payload)
    token1 = res1.json()["access_token"]
    headers1 = {"Authorization": f"Bearer {token1}"}
    
    await client.post("/api/v1/auth/login", json=login_payload)

    # List active sessions
    res_sessions = await client.get("/api/v1/sessions", headers=headers1)
    assert res_sessions.status_code == 200
    sessions_list = res_sessions.json()
    assert len(sessions_list) >= 2

    # Revoke secondary session
    target_session_id = sessions_list[1]["id"]
    res_revoke = await client.post(f"/api/v1/sessions/{target_session_id}/revoke", headers=headers1)
    assert res_revoke.status_code == 200

    # Assert session is deleted from DB
    res_sessions2 = await client.get("/api/v1/sessions", headers=headers1)
    assert len(res_sessions2.json()) == len(sessions_list) - 1

async def test_rbac_authorization_policies(client: AsyncClient, db_session: AsyncSession):
    """Asserts RBAC policies block unauthorized profiles and permit admins."""
    # 1. Register OrgAdmin (SuperAdmin) and Developer
    reg_admin = {
        "email": "admin@company.com",
        "password": "SecurePassword123!",
        "first_name": "Admin",
        "last_name": "Owner",
        "organization_name": "Company Corp",
        "domain": "company.com"
    }
    await client.post("/api/v1/auth/register", json=reg_admin)
    
    # Login Admin
    res_admin = await client.post("/api/v1/auth/login", json={"email": "admin@company.com", "password": "SecurePassword123!"})
    admin_token = res_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Fetch permissions (requires org:write) -> should work for Admin
    res_perms = await client.get("/api/v1/rbac/permissions", headers=admin_headers)
    assert res_perms.status_code == 200
    assert len(res_perms.json()) > 0

    # 2. Register a default user under the same organization (Mocking developer creation)
    # We can create a custom Developer role mapping and assign it
    q_org = select(Organization).where(Organization.domain == "company.com")
    org = (await db_session.execute(q_org)).scalar_one()

    hashed_pw = get_password_hash("DevPassword123!")
    dev_user = User(
        organization_id=org.id,
        email="dev@company.com",
        password_hash=hashed_pw,
        first_name="Dev",
        last_name="User",
        is_active=True
    )
    q_role = select(Role).where(Role.name == "Developer", Role.organization_id == org.id)
    dev_role = (await db_session.execute(q_role)).scalar_one()
    dev_user.roles.append(dev_role)
    db_session.add(dev_user)
    await db_session.commit()

    # Login Developer
    res_dev = await client.post("/api/v1/auth/login", json={"email": "dev@company.com", "password": "DevPassword123!"})
    dev_token = res_dev.json()["access_token"]
    dev_headers = {"Authorization": f"Bearer {dev_token}"}

    # Try fetching permissions (requires org:write) -> should fail (HTTP 403 Forbidden)
    res_perms_dev = await client.get("/api/v1/rbac/permissions", headers=dev_headers)
    assert res_perms_dev.status_code == 403
    assert "Requires permission: org:write" in res_perms_dev.json()["error"]["message"]

async def test_oauth_external_login_callbacks(client: AsyncClient, db_session: AsyncSession):
    """Asserts OAuth redirect urls allocation and profile matching callback routines."""
    # Login Redirect
    res_login = await client.get("/api/v1/oauth/login/github", follow_redirects=False)
    assert res_login.status_code == 307
    assert "github.com/login/oauth/authorize" in res_login.headers["location"]

    # Callback simulates token exchanges and shadow profile creations
    res_callback = await client.get("/api/v1/oauth/callback/github?code=sso_auth_code_100")
    assert res_callback.status_code == 200
    data = res_callback.json()
    assert "access_token" in data

    # Verify shadow user was inserted in db
    q_user = select(User).where(User.email == "oauth_github_user@aisep-enterprise.com")
    user = (await db_session.execute(q_user)).scalar_one_or_none()
    assert user is not None
    assert user.first_name == "SSO-Github"
