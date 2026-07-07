import pytest
import uuid
from datetime import datetime
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database_init import seed_database_defaults
from app.models.auth import User, Organization
from app.models.billing import SubscriptionPlan, BillingSubscription, APIUsageMeter, BillingInvoice
from app.models.audit import AuditLog
from app.core.security import create_access_token, get_password_hash

pytestmark = pytest.mark.asyncio

@pytest.fixture(autouse=True)
async def seed_data(db_session: AsyncSession):
    """Seed base permissions before running tests."""
    await seed_database_defaults(db_session)

@pytest.fixture
async def billing_setup(db_session: AsyncSession):
    """Bootstraps user contexts and tokens with billing scopes."""
    org = Organization(name="Billing Corp", domain="billing-corp.com", status="active")
    db_session.add(org)
    await db_session.flush()

    pwd_hash = get_password_hash("BillingSecure2026!")
    user = User(
        organization_id=org.id,
        email="billing-admin@billing-corp.com",
        password_hash=pwd_hash,
        first_name="Bill",
        last_name="Admin",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    await db_session.commit()

    token_all = create_access_token({
        "sub": str(user.id),
        "permissions": [
            "billing.view", "billing.manage"
        ]
    })
    token_none = create_access_token({
        "sub": str(user.id),
        "permissions": []
    })

    return {
        "org": org,
        "user": user,
        "headers_all": {"Authorization": f"Bearer {token_all}"},
        "headers_none": {"Authorization": f"Bearer {token_none}"}
    }

async def test_subscription_pricing_plans(client: AsyncClient, billing_setup: dict):
    """Verifies that billing pricing tiers (Starter, Professional, Business, Enterprise) are exposed."""
    headers = billing_setup["headers_all"]
    response = await client.get("/api/v1/billing/plans", headers=headers)
    assert response.status_code == 200
    plans = response.json()
    assert len(plans) == 4
    assert plans[0]["name"] == "Starter"
    assert plans[3]["name"] == "Enterprise"

async def test_user_subscribe_usage_and_audit(client: AsyncClient, billing_setup: dict, db_session: AsyncSession):
    """Verifies user subscription activation, Stripe ID mappings, and security audits logging."""
    headers = billing_setup["headers_all"]
    user = billing_setup["user"]

    # 1. Fetch Professional Plan id
    stmt_plan = select(SubscriptionPlan).where(SubscriptionPlan.name == "Professional")
    plan = (await db_session.execute(stmt_plan)).scalar_one()

    # 2. Trigger subscription
    sub_payload = {"plan_id": str(plan.id)}
    response = await client.post("/api/v1/billing/subscribe", json=sub_payload, headers=headers)
    assert response.status_code == 200
    sub_data = response.json()
    assert sub_data["status"] == "active"
    assert "sub_mock" in sub_data["stripe_subscription_id"]

    # 3. Simulate and assert API usage increments
    from app.services.billing import BillingService
    from app.repositories.billing import (
        BillingSubscriptionRepository,
        SubscriptionPlanRepository,
        APIUsageMeterRepository,
        BillingInvoiceRepository,
        AuditLogRepository
    )
    service = BillingService(
        BillingSubscriptionRepository(db_session),
        SubscriptionPlanRepository(db_session),
        APIUsageMeterRepository(db_session),
        BillingInvoiceRepository(db_session),
        AuditLogRepository(db_session)
    )
    
    await service.log_api_usage(user.id, tokens=5000)
    await service.log_api_usage(user.id, tokens=2000)

    resp_usage = await client.get("/api/v1/billing/usage", headers=headers)
    assert resp_usage.status_code == 200
    usage_data = resp_usage.json()
    assert usage_data["api_calls_count"] == 2
    assert usage_data["token_count"] == 7000

    # 4. Assert Audit logs entries exist for subscription
    user_id = user.id
    db_session.expire_all()
    stmt_audit = select(AuditLog).where(AuditLog.user_id == user_id)
    audits = (await db_session.execute(stmt_audit)).scalars().all()
    assert len(audits) >= 1
    assert audits[0].action == "billing.subscribe"

async def test_invoice_registration(client: AsyncClient, billing_setup: dict, db_session: AsyncSession):
    """Verifies that billing invoices are registered successfully with GST inputs."""
    headers = billing_setup["headers_all"]
    user = billing_setup["user"]

    # Seed subscription
    stmt_plan = select(SubscriptionPlan).where(SubscriptionPlan.name == "Professional")
    plan = (await db_session.execute(stmt_plan)).scalar_one()

    sub = BillingSubscription(
        user_id=user.id,
        plan_id=plan.id,
        status="active",
        current_period_end=datetime.utcnow()
    )
    db_session.add(sub)
    await db_session.commit()

    # Create Invoice
    response = await client.post(
        f"/api/v1/billing/invoices?subscription_id={sub.id}&amount=49.00&gst=GSTIN12345678",
        headers=headers
    )
    assert response.status_code == 200
    invoice = response.json()
    assert invoice["amount"] == 49.00
    assert invoice["gst_number"] == "GSTIN12345678"

async def test_billing_rbac_blocking(client: AsyncClient, billing_setup: dict):
    """Asserts that requests lacking Billing scopes return HTTP 403 Forbidden."""
    headers = billing_setup["headers_none"]
    response = await client.get("/api/v1/billing/plans", headers=headers)
    assert response.status_code == 403
