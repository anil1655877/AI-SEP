import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class DiscoveryRequest(BaseModel):
    project_path: str

    model_config = {"from_attributes": True}

class GenerationResponse(BaseModel):
    job_id: str
    test_type: str

    model_config = {"from_attributes": True}

class CoverageReport(BaseModel):
    suite_id: uuid.UUID
    generated_at: datetime
    total_coverage: float
    file_coverage: Optional[Dict[str, float]] = None
    summary: Optional[str] = None

    model_config = {"from_attributes": True}

class MutationReport(BaseModel):
    suite_id: uuid.UUID
    generated_at: datetime
    mutation_score: float
    details: Optional[Dict[str, Any]] = None
    summary: Optional[str] = None

    model_config = {"from_attributes": True}

class RecommendationReport(BaseModel):
    recommendations: List[Dict[str, Any]]

    model_config = {"from_attributes": True}
