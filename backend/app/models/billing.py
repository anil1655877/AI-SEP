import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, DateTime, Float, Integer, ForeignKey, JSON, Index, Boolean
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.models.base import BaseModel, Base, GUID

class SubscriptionPlan(BaseModel):
    __tablename__ = "subscription_plans"
    __test__ = False

    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)  # Starter, Professional, Business, Enterprise
    price: Mapped[float] = mapped_column(Float, nullable=False)
    max_seats: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    max_tokens: Mapped[int] = mapped_column(Integer, default=100000, nullable=False)
    max_storage: Mapped[int] = mapped_column(Integer, default=5000000000, nullable=False)  # Bytes (e.g. 5GB)

class BillingSubscription(BaseModel):
    __tablename__ = "billing_subscriptions"
    __test__ = False

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    plan_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("subscription_plans.id", ondelete="RESTRICT"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)  # active, trialing, canceled, past_due
    current_period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    stripe_subscription_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    plan = relationship("SubscriptionPlan")

class APIUsageMeter(BaseModel):
    __tablename__ = "api_usage_meters"
    __test__ = False

    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    api_calls_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    storage_bytes_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

class BillingInvoice(BaseModel):
    __tablename__ = "billing_invoices"
    __test__ = False

    subscription_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("billing_subscriptions.id", ondelete="CASCADE"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="paid", nullable=False)  # paid, pending, failed
    invoice_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    gst_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

# Indexes
Index("ix_billing_subscriptions_user", BillingSubscription.user_id)
Index("ix_api_usage_meters_user", APIUsageMeter.user_id)
