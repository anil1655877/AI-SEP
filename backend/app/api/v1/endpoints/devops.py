import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import get_current_active_user, require_permission
from app.schemas.devops import (
    PipelineCreate,
    PipelineResponse,
    PipelineRunResponse,
    EnvironmentCreate,
    EnvironmentResponse,
    DeploymentCreate,
    DeploymentResponse,
    ReleaseCreate,
    ReleaseResponse,
    DoraMetricsResponse,
    AISecurityReport,
)
from app.services.devops import DevOpsService

router = APIRouter(prefix="/devops", tags=["DevOps & Release Platform"])

def get_devops_service() -> DevOpsService:
    return DevOpsService()

@router.post("/pipelines", response_model=PipelineResponse, dependencies=[Depends(require_permission("pipeline.create"))])
async def create_pipeline(
    request: PipelineCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Create a new CI/CD pipeline definition."""
    try:
        pipeline = await service.create_pipeline(request, user.id, db)
        await db.commit()
        return pipeline
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/pipelines/{id}/execute", response_model=PipelineRunResponse, dependencies=[Depends(require_permission("pipeline.execute"))])
async def execute_pipeline(
    id: uuid.UUID,
    branch: Optional[str] = Query(None),
    commit_sha: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Trigger the manual execution of a pipeline build."""
    try:
        run = await service.trigger_pipeline(id, branch, commit_sha, "manual", db)
        await db.commit()
        await db.refresh(run)
        # Fetch run with loaded stages/jobs
        run_full = await service.get_run_details(run.id, db)
        return run_full or run
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/pipelines/runs/{id}", response_model=PipelineRunResponse)
async def get_run_details(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Retrieve detailed execution logs, stages and jobs for a pipeline run."""
    run = await service.get_run_details(id, db)
    if not run:
        raise HTTPException(status_code=404, detail="Pipeline run execution not found.")
    return run

@router.post("/environments", response_model=EnvironmentResponse)
async def create_environment(
    request: EnvironmentCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Register a target deployment environment (e.g. Staging, Production)."""
    try:
        env = await service.create_environment(request, db)
        await db.commit()
        return env
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/environments", response_model=List[EnvironmentResponse])
async def list_environments(
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """List all target environments."""
    return await service.list_environments(db)

@router.post("/deployments", response_model=DeploymentResponse, dependencies=[Depends(require_permission("deployment.create"))])
async def deploy_build(
    request: DeploymentCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Promote or deploy an artifact to a target environment."""
    try:
        deployment = await service.deploy_build(request, db)
        await db.commit()
        return deployment
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/deployments/{id}/rollback", response_model=DeploymentResponse, dependencies=[Depends(require_permission("deployment.rollback"))])
async def rollback_deployment(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Trigger the rollback of a deployment to its previous stable version."""
    try:
        rolled = await service.rollback_deployment(id, db)
        await db.commit()
        return rolled
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/releases", response_model=ReleaseResponse, dependencies=[Depends(require_permission("release.manage"))])
async def create_release(
    request: ReleaseCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Create a new release planning timeline."""
    try:
        release = await service.create_release(request, db)
        await db.commit()
        return release
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/releases/{id}/approve", response_model=ReleaseResponse, dependencies=[Depends(require_permission("release.manage"))])
async def approve_release(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Approve a release gate for production deployment."""
    try:
        release = await service.approve_release(id, db)
        await db.commit()
        return release
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/releases", response_model=List[ReleaseResponse], dependencies=[Depends(require_permission("release.manage"))])
async def list_releases(
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """List all releases."""
    return await service.list_releases(db)

@router.get("/analytics/dora", response_model=DoraMetricsResponse)
async def get_dora_metrics(
    project_id: Optional[uuid.UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Retrieve DORA metrics analytics."""
    return await service.get_dora_metrics(project_id, db)

@router.post("/ai/release-risk")
async def get_ai_release_risk(
    release_id: uuid.UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Predict deployment risk levels and rollback recommendations using AI analysis."""
    try:
        return await service.get_ai_release_risk(release_id, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/security/scan", response_model=AISecurityReport)
async def run_security_scan(
    project_path: str = Query(...),
    user=Depends(get_current_active_user),
    service: DevOpsService = Depends(get_devops_service),
):
    """Scan workspace codebase for secrets, packages CVE vulnerabilities and compliance licenses."""
    return await service.run_security_scan(project_path)
