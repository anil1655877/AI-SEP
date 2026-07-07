import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import get_current_active_user, require_permission
from app.schemas.billing import (
    SubscriptionPlanResponse,
    BillingSubscriptionCreate,
    BillingSubscriptionResponse,
    UsageMeterResponse,
    InvoiceResponse,
)
from app.repositories.billing import (
    SubscriptionPlanRepository,
    BillingSubscriptionRepository,
    APIUsageMeterRepository,
    BillingInvoiceRepository,
    AuditLogRepository,
)
from app.services.billing import BillingService
from app.models.auth import User

router = APIRouter(prefix="/billing", tags=["Billing & Subscription Management"])

# Dependency Providers
def get_billing_service(db: AsyncSession = Depends(get_db)) -> BillingService:
    return BillingService(
        BillingSubscriptionRepository(db),
        SubscriptionPlanRepository(db),
        APIUsageMeterRepository(db),
        BillingInvoiceRepository(db),
        AuditLogRepository(db)
    )

@router.get("/plans", response_model=List[SubscriptionPlanResponse], dependencies=[Depends(require_permission("billing.view"))])
async def list_subscription_plans(
    service: BillingService = Depends(get_billing_service),
):
    """Retrieve available subscription pricing tiers."""
    return await service.get_plans()

@router.post("/subscribe", response_model=BillingSubscriptionResponse, dependencies=[Depends(require_permission("billing.manage"))])
async def subscribe_user_plan(
    request: BillingSubscriptionCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
    service: BillingService = Depends(get_billing_service),
):
    """Subscribe current user to an enterprise pricing tier."""
    try:
        sub = await service.subscribe_user(current_user.id, request.plan_id)
        await db.commit()
        return sub
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/usage", response_model=UsageMeterResponse, dependencies=[Depends(require_permission("billing.view"))])
async def query_billing_usage(
    current_user: User = Depends(get_current_active_user),
    service: BillingService = Depends(get_billing_service),
):
    """Query current api calls and tokens usage metrics."""
    return await service.get_usage_metrics(current_user.id)

@router.post("/invoices", response_model=InvoiceResponse, dependencies=[Depends(require_permission("billing.manage"))])
async def create_billing_invoice(
    subscription_id: uuid.UUID = Query(...),
    amount: float = Query(...),
    gst: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    service: BillingService = Depends(get_billing_service),
):
    """Register payment transaction invoice record."""
    try:
        invoice = await service.generate_invoice(subscription_id, amount, gst)
        await db.commit()
        return invoice
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
