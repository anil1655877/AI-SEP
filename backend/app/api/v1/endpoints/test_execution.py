import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
import io

from app.core.database import get_db
from app.core.rbac import get_current_active_user, require_permission
from app.schemas.test_execution import (
    TestExecutionRequest,
    TestExecutionJobResponse,
    TestScheduleRequest,
    TestScheduleResponse,
    TestAnalyticsResponse,
    AIAnalysisResponse,
    AIReadinessResponse,
)
from app.services.test_executor import TestExecutorService

router = APIRouter(prefix="/test-execution", tags=["Test Execution Engine"])

def get_executor_service() -> TestExecutorService:
    return TestExecutorService()

@router.post("/run", response_model=TestExecutionJobResponse, dependencies=[Depends(require_permission("test.execute"))])
async def trigger_execution(
    request: TestExecutionRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Trigger immediate execution of test cases in a test suite."""
    try:
        job = await service.trigger_execution(request, user.id, db)
        await db.commit()
        # Reload job with runs
        job_full = await service.get_job_status(job.id, db)
        return job_full or job
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/jobs/{job_id}", response_model=TestExecutionJobResponse, dependencies=[Depends(require_permission("test.execute"))])
async def get_job_status(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Retrieve the real-time status and logs of a test execution job."""
    job = await service.get_job_status(job_id, db)
    if not job:
        raise HTTPException(status_code=404, detail="TestExecutionJob not found.")
    return job

@router.post("/jobs/{job_id}/cancel", dependencies=[Depends(require_permission("test.cancel"))])
async def cancel_execution(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Cancel a pending or running execution job."""
    success = await service.cancel_execution(job_id, db)
    if not success:
        raise HTTPException(status_code=400, detail="Job is not in cancellable state or not found.")
    return {"status": "cancelled", "message": f"Job {job_id} cancelled successfully."}

@router.post("/schedules", response_model=TestScheduleResponse, dependencies=[Depends(require_permission("test.schedule"))])
async def create_schedule(
    request: TestScheduleRequest,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Configure a new execution schedule (recurring cron job)."""
    try:
        schedule = await service.create_schedule(request, user.id, db)
        await db.commit()
        return schedule
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/schedules", response_model=List[TestScheduleResponse], dependencies=[Depends(require_permission("test.schedule"))])
async def list_schedules(
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """List all configured test schedules."""
    return await service.list_schedules(db)

@router.delete("/schedules/{schedule_id}", dependencies=[Depends(require_permission("test.schedule"))])
async def delete_schedule(
    schedule_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Delete a test schedule by ID."""
    success = await service.delete_schedule(schedule_id, db)
    if not success:
        raise HTTPException(status_code=404, detail="Schedule not found.")
    return {"status": "deleted", "message": "Schedule deleted successfully."}

@router.get("/analytics", response_model=TestAnalyticsResponse, dependencies=[Depends(require_permission("analytics.view"))])
async def get_analytics(
    suite_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Fetch aggregated test execution analytics (flaky tests, duration trends, failure clusters)."""
    return await service.get_analytics(suite_id, db)

@router.get("/ai/readiness/{suite_id}", response_model=AIReadinessResponse, dependencies=[Depends(require_permission("analytics.view"))])
async def get_ai_readiness(
    suite_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Retrieve release readiness and quality scores generated by AI engine evaluation."""
    return await service.get_ai_readiness(suite_id, db)

@router.post("/ai/analyze-failure/{run_id}", response_model=AIAnalysisResponse, dependencies=[Depends(require_permission("analytics.view"))])
async def get_ai_failure_analysis(
    run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Analyze a failed test run using LLM to extract root causes and suggest retry actions."""
    try:
        return await service.get_ai_failure_analysis(run_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/reports/{suite_id}/export", dependencies=[Depends(require_permission("report.view"))])
async def export_report(
    suite_id: uuid.UUID,
    format: str = Query("csv", description="Format: csv, html, pdf"),
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: TestExecutorService = Depends(get_executor_service),
):
    """Export test results and metrics in CSV, HTML or PDF formats."""
    try:
        report_data = await service.get_report_export(suite_id, format, db)
        if format == "pdf":
            return StreamingResponse(
                io.BytesIO(report_data["content"]),
                media_type=report_data["media_type"],
                headers={"Content-Disposition": f"attachment; filename={report_data['filename']}"}
            )
        else:
            return Response(
                content=report_data["content"],
                media_type=report_data["media_type"],
                headers={"Content-Disposition": f"attachment; filename={report_data['filename']}"}
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
