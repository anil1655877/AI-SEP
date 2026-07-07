import uuid
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.base import BaseService
from app.repositories.billing import (
    SubscriptionPlanRepository,
    BillingSubscriptionRepository,
    APIUsageMeterRepository,
    BillingInvoiceRepository,
    AuditLogRepository
)
from app.models.billing import SubscriptionPlan, BillingSubscription, APIUsageMeter, BillingInvoice
from app.models.audit import AuditLog

class BillingService(BaseService[BillingSubscription]):
    def __init__(
        self,
        repository: BillingSubscriptionRepository,
        plan_repo: SubscriptionPlanRepository,
        meter_repo: APIUsageMeterRepository,
        invoice_repo: BillingInvoiceRepository,
        audit_repo: AuditLogRepository
    ):
        super().__init__(repository)
        self.sub_repo = repository
        self.plan_repo = plan_repo
        self.meter_repo = meter_repo
        self.invoice_repo = invoice_repo
        self.audit_repo = audit_repo

    async def get_plans(self) -> List[SubscriptionPlan]:
        """Fetch all configured billing tiers."""
        stmt = select(SubscriptionPlan).order_by(SubscriptionPlan.price)
        return list((await self.plan_repo.db.execute(stmt)).scalars().all())

    async def get_user_subscription(self, user_id: uuid.UUID) -> Optional[BillingSubscription]:
        """Fetch active user subscription."""
        stmt = select(BillingSubscription).where(
            BillingSubscription.user_id == user_id,
            BillingSubscription.status == "active"
        ).order_by(desc := BillingSubscription.created_at.desc())
        return (await self.sub_repo.db.execute(stmt)).scalars().first()

    async def subscribe_user(self, user_id: uuid.UUID, plan_id: uuid.UUID) -> BillingSubscription:
        """Create a plan subscription (simulating Stripe / payment integrations)."""
        # Cancel any active subscription
        stmt_active = select(BillingSubscription).where(
            BillingSubscription.user_id == user_id,
            BillingSubscription.status == "active"
        )
        active_subs = (await self.sub_repo.db.execute(stmt_active)).scalars().all()
        for sub in active_subs:
            sub.status = "canceled"
            self.sub_repo.db.add(sub)

        # Create new subscription
        new_sub = BillingSubscription(
            user_id=user_id,
            plan_id=plan_id,
            status="active",
            current_period_end=datetime.utcnow() + timedelta(days=30),
            stripe_subscription_id=f"sub_mock_{uuid.uuid4().hex[:12]}"
        )
        self.sub_repo.db.add(new_sub)
        await self.sub_repo.db.flush()

        # Initialize Usage Meter
        stmt_meter = select(APIUsageMeter).where(APIUsageMeter.user_id == user_id)
        meter = (await self.meter_repo.db.execute(stmt_meter)).scalar_one_or_none()
        if not meter:
            meter = APIUsageMeter(user_id=user_id, api_calls_count=0, token_count=0, storage_bytes_used=0)
            self.meter_repo.db.add(meter)

        # Log Security Audit
        await self.log_security_audit(
            user_id=user_id,
            action="billing.subscribe",
            ip_address="127.0.0.1",
            user_agent="Vite/React Client",
            details={"plan_id": str(plan_id), "subscription_id": str(new_sub.id)}
        )

        return new_sub

    async def log_api_usage(self, user_id: uuid.UUID, tokens: int = 0, storage_bytes: int = 0) -> None:
        """Increment usage metrics (API counts, tokens consumed, storage)."""
        stmt = select(APIUsageMeter).where(APIUsageMeter.user_id == user_id)
        meter = (await self.meter_repo.db.execute(stmt)).scalar_one_or_none()
        if not meter:
            meter = APIUsageMeter(user_id=user_id, api_calls_count=1, token_count=tokens, storage_bytes_used=storage_bytes)
        else:
            meter.api_calls_count += 1
            meter.token_count += tokens
            if storage_bytes > 0:
                meter.storage_bytes_used += storage_bytes
        self.meter_repo.db.add(meter)
        await self.meter_repo.db.flush()

    async def get_usage_metrics(self, user_id: uuid.UUID) -> APIUsageMeter:
        """Retrieve usage statistics."""
        stmt = select(APIUsageMeter).where(APIUsageMeter.user_id == user_id)
        meter = (await self.meter_repo.db.execute(stmt)).scalar_one_or_none()
        if not meter:
            meter = APIUsageMeter(user_id=user_id, api_calls_count=0, token_count=0, storage_bytes_used=0)
            self.meter_repo.db.add(meter)
            await self.meter_repo.db.flush()
        return meter

    async def generate_invoice(self, subscription_id: uuid.UUID, amount: float, gst: Optional[str] = None) -> BillingInvoice:
        """Register invoice receipt."""
        invoice = BillingInvoice(
            subscription_id=subscription_id,
            amount=amount,
            status="paid",
            invoice_url=f"https://billing.ai-sep.com/invoices/inv_{uuid.uuid4().hex[:8]}.pdf",
            gst_number=gst
        )
        self.invoice_repo.db.add(invoice)
        await self.invoice_repo.db.flush()
        return invoice

    async def log_security_audit(
        self,
        user_id: Optional[uuid.UUID],
        action: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[dict] = None
    ) -> AuditLog:
        """Logs auditable events for ISO 27001 SOC2 alignments."""
        log = AuditLog(
            user_id=user_id,
            action=action,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details or {}
        )
        self.audit_repo.db.add(log)
        await self.audit_repo.db.flush()
        return log
