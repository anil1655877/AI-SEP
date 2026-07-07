import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class PipelineCreate(BaseModel):
    repository_id: uuid.UUID
    name: str
    yaml_config: str

    model_config = {"from_attributes": True}

class PipelineResponse(BaseModel):
    id: uuid.UUID
    repository_id: uuid.UUID
    name: str
    yaml_config: str
    is_active: bool

    model_config = {"from_attributes": True}

class PipelineJobResponse(BaseModel):
    id: uuid.UUID
    stage_id: uuid.UUID
    name: str
    status: str
    logs: Optional[str] = None
    duration_ms: Optional[int] = None

    model_config = {"from_attributes": True}

class PipelineStageResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    name: str
    status: str
    position: int
    jobs: List[PipelineJobResponse] = []

    model_config = {"from_attributes": True}

class PipelineRunResponse(BaseModel):
    id: uuid.UUID
    pipeline_id: uuid.UUID
    commit_sha: Optional[str] = None
    branch: Optional[str] = None
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    logs: Optional[str] = None
    trigger_type: str
    dora_lead_time_ms: Optional[int] = None
    stages: List[PipelineStageResponse] = []

    model_config = {"from_attributes": True}

class EnvironmentCreate(BaseModel):
    name: str
    project_id: Optional[uuid.UUID] = None
    variables: Optional[Dict[str, str]] = Field(default_factory=dict)
    secrets: Optional[Dict[str, str]] = Field(default_factory=dict)

    model_config = {"from_attributes": True}

class EnvironmentResponse(BaseModel):
    id: uuid.UUID
    name: str
    project_id: Optional[uuid.UUID] = None
    variables: Dict[str, str] = {}
    secrets: Dict[str, str] = {}

    model_config = {"from_attributes": True}

class DeploymentCreate(BaseModel):
    run_id: uuid.UUID
    environment_id: uuid.UUID
    strategy: Optional[str] = "rolling"
    version: str

    model_config = {"from_attributes": True}

class DeploymentResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    environment_id: uuid.UUID
    status: str
    strategy: str
    version: str
    created_at: datetime

    model_config = {"from_attributes": True}

class ReleaseCreate(BaseModel):
    name: str
    version: str
    release_notes: Optional[str] = None
    change_log: Optional[Dict[str, Any]] = Field(default_factory=dict)
    scheduled_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

class ReleaseResponse(BaseModel):
    id: uuid.UUID
    name: str
    version: str
    release_notes: Optional[str] = None
    change_log: Dict[str, Any] = {}
    status: str
    scheduled_at: Optional[datetime] = None

    model_config = {"from_attributes": True}

class DoraMetricsResponse(BaseModel):
    deployment_frequency: float = 0.0  # deployments per day
    lead_time_min: float = 0.0  # lead time in minutes
    mean_time_to_recovery_min: float = 0.0  # MTTR in minutes
    change_failure_rate: float = 0.0  # percentage of failed runs (0 to 100)

class AISecurityReport(BaseModel):
    secrets_detected: List[Dict[str, Any]] = []
    vulnerabilities_detected: List[Dict[str, Any]] = []
    license_compliance: List[Dict[str, Any]] = []
