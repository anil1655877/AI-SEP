from app.repositories.base import BaseRepository
from app.models.billing import SubscriptionPlan, BillingSubscription, APIUsageMeter, BillingInvoice
from app.models.audit import AuditLog

class SubscriptionPlanRepository(BaseRepository):
    model = SubscriptionPlan

class BillingSubscriptionRepository(BaseRepository):
    model = BillingSubscription

class APIUsageMeterRepository(BaseRepository):
    model = APIUsageMeter

class BillingInvoiceRepository(BaseRepository):
    model = BillingInvoice

class AuditLogRepository(BaseRepository):
    model = AuditLog
