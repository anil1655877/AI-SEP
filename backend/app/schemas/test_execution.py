import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class EnvironmentConfig(BaseModel):
    browser: Optional[str] = "chrome"
    os: Optional[str] = "linux"
    python_version: Optional[str] = "3.11"
    node_version: Optional[str] = "20"
    env_vars: Optional[Dict[str, str]] = Field(default_factory=dict)
    secrets: Optional[Dict[str, str]] = Field(default_factory=dict)

    model_config = {"from_attributes": True}

class RetryPolicy(BaseModel):
    max_retries: int = 3
    delay_seconds: int = 10

    model_config = {"from_attributes": True}

class TestExecutionRequest(BaseModel):
    suite_id: uuid.UUID
    test_case_ids: Optional[List[uuid.UUID]] = None
    environment_config: Optional[EnvironmentConfig] = None
    trigger_type: Optional[str] = "manual"
    priority: Optional[str] = "medium"

    model_config = {"from_attributes": True}

class TestRunResponse(BaseModel):
    id: uuid.UUID
    test_case_id: uuid.UUID
    execution_job_id: Optional[uuid.UUID] = None
    executed_at: datetime
    duration_ms: Optional[int] = None
    success: bool
    log_url: Optional[str] = None
    result: Optional[Dict[str, Any]] = None

    model_config = {"from_attributes": True}

class TestExecutionJobResponse(BaseModel):
    id: uuid.UUID
    suite_id: uuid.UUID
    status: str
    trigger_type: str
    priority: str
    environment_config: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    runs: List[TestRunResponse] = []

    model_config = {"from_attributes": True}

class TestScheduleRequest(BaseModel):
    suite_id: uuid.UUID
    name: str
    cron_expression: Optional[str] = None
    priority: Optional[str] = "medium"
    timeout_seconds: Optional[int] = 3600
    retry_policy: Optional[Dict[str, Any]] = None
    environment_config: Optional[EnvironmentConfig] = None
    is_active: Optional[bool] = True

    model_config = {"from_attributes": True}

class TestScheduleResponse(BaseModel):
    id: uuid.UUID
    suite_id: uuid.UUID
    name: str
    cron_expression: Optional[str] = None
    next_run_at: Optional[datetime] = None
    priority: str
    timeout_seconds: int
    retry_policy: Optional[Dict[str, Any]] = None
    environment_config: Optional[Dict[str, Any]] = None
    is_active: bool
    created_by_id: Optional[uuid.UUID] = None

    model_config = {"from_attributes": True}

class PassFailTrend(BaseModel):
    date: str
    passed: int
    failed: int

class FlakyTestDetails(BaseModel):
    test_case_id: uuid.UUID
    name: str
    pass_rate: float
    fail_count: int
    total_runs: int

class FailureCluster(BaseModel):
    error_message: str
    count: int
    test_cases: List[Dict[str, Any]]

class DurationTrend(BaseModel):
    date: str
    duration_ms: float

class CoverageTrend(BaseModel):
    date: str
    coverage_percent: float

class MutationTrend(BaseModel):
    date: str
    mutation_score: float

class TestAnalyticsResponse(BaseModel):
    pass_fail_trends: List[PassFailTrend]
    flaky_tests: List[FlakyTestDetails]
    failure_clusters: List[FailureCluster]
    duration_trends: List[DurationTrend]
    coverage_trends: List[CoverageTrend]
    mutation_trends: List[MutationTrend]

    model_config = {"from_attributes": True}

class AIAnalysisResponse(BaseModel):
    run_id: uuid.UUID
    failure_reason: str
    root_cause: str
    retry_recommendation: str
    confidence: float

    model_config = {"from_attributes": True}

class AIReadinessResponse(BaseModel):
    suite_id: uuid.UUID
    readiness_score: float
    quality_score: float
    recommendations: List[str]

    model_config = {"from_attributes": True}
