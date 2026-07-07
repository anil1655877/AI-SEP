import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel

class SubscriptionPlanResponse(BaseModel):
    id: uuid.UUID
    name: str
    price: float
    max_seats: int
    max_tokens: int
    max_storage: int

    model_config = {"from_attributes": True}

class BillingSubscriptionCreate(BaseModel):
    plan_id: uuid.UUID

class BillingSubscriptionResponse(BaseModel):
    id: uuid.UUID
    plan_id: uuid.UUID
    status: str
    current_period_end: datetime
    stripe_subscription_id: Optional[str] = None
    plan: Optional[SubscriptionPlanResponse] = None

    model_config = {"from_attributes": True}

class UsageMeterResponse(BaseModel):
    api_calls_count: int
    token_count: int
    storage_bytes_used: int

    model_config = {"from_attributes": True}

class InvoiceResponse(BaseModel):
    id: uuid.UUID
    subscription_id: uuid.UUID
    amount: float
    status: str
    invoice_url: Optional[str] = None
    gst_number: Optional[str] = None

    model_config = {"from_attributes": True}
