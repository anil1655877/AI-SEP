import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class MetricCreate(BaseModel):
    name: str
    value: float
    tags: Optional[Dict[str, str]] = Field(default_factory=dict)

    model_config = {"from_attributes": True}

class MetricResponse(BaseModel):
    id: uuid.UUID
    name: str
    value: float
    timestamp: datetime
    tags: Dict[str, str] = {}

    model_config = {"from_attributes": True}

class AlertRuleCreate(BaseModel):
    name: str
    metric_name: str
    threshold: float
    comparison: Optional[str] = "gt"
    duration_sec: Optional[int] = 60
    severity: Optional[str] = "warning"
    is_active: Optional[bool] = True

    model_config = {"from_attributes": True}

class AlertRuleResponse(BaseModel):
    id: uuid.UUID
    name: str
    metric_name: str
    threshold: float
    comparison: str
    duration_sec: int
    severity: str
    is_active: bool

    model_config = {"from_attributes": True}

class IncidentResponse(BaseModel):
    id: uuid.UUID
    rule_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = None
    severity: str
    status: str
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}

class TraceSpanCreate(BaseModel):
    trace_id: str
    parent_span_id: Optional[str] = None
    span_id: str
    name: str
    service_name: str
    started_at: datetime
    completed_at: datetime
    duration_ms: int
    metadata_json: Optional[Dict[str, Any]] = Field(default_factory=dict)

    model_config = {"from_attributes": True}

class TraceSpanResponse(BaseModel):
    id: uuid.UUID
    trace_id: str
    parent_span_id: Optional[str] = None
    span_id: str
    name: str
    service_name: str
    started_at: datetime
    completed_at: datetime
    duration_ms: int
    metadata_json: Dict[str, Any] = {}

    model_config = {"from_attributes": True}

class CentralLogCreate(BaseModel):
    trace_id: Optional[str] = None
    service_name: str
    level: str
    message: str
    metadata_json: Optional[Dict[str, Any]] = Field(default_factory=dict)

    model_config = {"from_attributes": True}

class CentralLogResponse(BaseModel):
    id: uuid.UUID
    trace_id: Optional[str] = None
    service_name: str
    level: str
    message: str
    timestamp: datetime
    metadata_json: Dict[str, Any] = {}

    model_config = {"from_attributes": True}

class DashboardCreate(BaseModel):
    title: str
    layout: Optional[Dict[str, Any]] = Field(default_factory=dict)
    is_default: Optional[bool] = False

    model_config = {"from_attributes": True}

class DashboardResponse(BaseModel):
    id: uuid.UUID
    title: str
    layout: Dict[str, Any] = {}
    is_default: bool

    model_config = {"from_attributes": True}

class AIOpsIncidentDiagnosis(BaseModel):
    incident_id: uuid.UUID
    predicted_root_cause: str
    capacity_prediction: str
    failure_prediction: str
    auto_remediation_suggestions: List[str] = []
    performance_optimization_suggestions: List[str] = []
