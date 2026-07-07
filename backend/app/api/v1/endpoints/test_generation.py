import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import get_current_active_user, require_permission
from app.schemas.test_generation import (
    DiscoveryRequest,
    GenerationResponse,
    CoverageReport,
    MutationReport,
    RecommendationReport,
)
from app.services.test_generator import TestGeneratorService

router = APIRouter(prefix="/test-generation", tags=["Test Generation"])

# Dependency injection for the service
def get_test_generator_service() -> TestGeneratorService:
    return TestGeneratorService()

@router.post("/discover", response_model=DiscoveryRequest, dependencies=[Depends(require_permission("test:discover"))])
async def discover_behaviors(
    request: DiscoveryRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestGeneratorService = Depends(get_test_generator_service),
):
    """Trigger the AI Test Discovery Engine.
    The operation is performed asynchronously – a background task will
    start the discovery process and store results in the metadata table.
    """
    try:
        background_tasks.add_task(service.discover_and_store, request.project_path, user.id, db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return request

@router.post("/generate/{test_type}", response_model=GenerationResponse, dependencies=[Depends(require_permission("test:generate"))])
async def generate_tests(
    test_type: str,
    request: DiscoveryRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestGeneratorService = Depends(get_test_generator_service),
):
    """Generate tests of a specific type (unit, integration, api, playwright, websocket, db, security, performance)."""
    allowed = ["unit", "integration", "api", "playwright", "websocket", "db", "security", "performance"]
    if test_type not in allowed:
        raise HTTPException(status_code=400, detail="Invalid test_type")
    job_id = str(uuid.uuid4())
    background_tasks.add_task(service.generate_and_store, test_type, request, job_id, user.id, db)
    return GenerationResponse(job_id=job_id, test_type=test_type)

@router.get("/coverage/{job_id}", response_model=CoverageReport, dependencies=[Depends(require_permission("test:coverage"))])
async def get_coverage(job_id: str, db: AsyncSession = Depends(get_db), user=Depends(get_current_active_user), service: TestGeneratorService = Depends(get_test_generator_service)):
    report = await service.get_coverage_report(job_id, db)
    if not report:
        raise HTTPException(status_code=404, detail="Coverage report not found")
    return report

@router.get("/mutation/{job_id}", response_model=MutationReport, dependencies=[Depends(require_permission("test:mutation"))])
async def get_mutation_report(job_id: str, db: AsyncSession = Depends(get_db), user=Depends(get_current_active_user), service: TestGeneratorService = Depends(get_test_generator_service)):
    report = await service.get_mutation_report(job_id, db)
    if not report:
        raise HTTPException(status_code=404, detail="Mutation report not found")
    return report

@router.get("/recommendations/{job_id}", response_model=RecommendationReport, dependencies=[Depends(require_permission("test:recommend"))])
async def get_recommendations(job_id: str, db: AsyncSession = Depends(get_db), user=Depends(get_current_active_user), service: TestGeneratorService = Depends(get_test_generator_service)):
    rec = await service.get_recommendations(job_id, db)
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendations not found")
    return rec
