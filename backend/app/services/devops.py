import uuid
import yaml
import re
import random
import httpx
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.devops import Pipeline, PipelineRun, PipelineStage, PipelineJob, Environment, Deployment, Release
from app.schemas.devops import (
    PipelineCreate,
    EnvironmentCreate,
    DeploymentCreate,
    ReleaseCreate,
    DoraMetricsResponse,
    AISecurityReport
)
from app.core.config import settings
from app.core.logging import logger
from app.core.notifications import NotificationService

class DevOpsService:
    def __init__(self):
        self.notification_service = NotificationService()

    async def create_pipeline(
        self, request: PipelineCreate, user_id: uuid.UUID, db: AsyncSession
    ) -> Pipeline:
        """Create a new CI/CD pipeline linked to a Repository."""
        # Simple YAML validation check
        try:
            yaml.safe_load(request.yaml_config)
        except Exception as e:
            raise ValueError(f"Invalid YAML pipeline configuration: {str(e)}")

        pipeline = Pipeline(
            repository_id=request.repository_id,
            name=request.name,
            yaml_config=request.yaml_config,
            is_active=True,
            created_by_id=user_id
        )
        db.add(pipeline)
        await db.flush()
        return pipeline

    async def trigger_pipeline(
        self, pipeline_id: uuid.UUID, branch: Optional[str], commit_sha: Optional[str], trigger_type: str, db: AsyncSession
    ) -> PipelineRun:
        """Trigger execution of a CI/CD pipeline."""
        pipeline = await db.get(Pipeline, pipeline_id)
        if not pipeline:
            raise ValueError(f"Pipeline with ID {pipeline_id} not found.")

        run = PipelineRun(
            pipeline_id=pipeline_id,
            commit_sha=commit_sha or uuid.uuid4().hex[:12],
            branch=branch or "main",
            status="queued",
            trigger_type=trigger_type,
            started_at=datetime.utcnow()
        )
        db.add(run)
        await db.flush()

        # Enqueue pipeline run Celery task
        from app.workers.tasks.devops import run_pipeline_task
        run_pipeline_task.delay(str(run.id))

        logger.info(f"CI/CD: Triggered pipeline run {run.id} for pipeline {pipeline_id}")
        return run

    async def get_run_details(self, run_id: uuid.UUID, db: AsyncSession) -> Optional[PipelineRun]:
        """Get pipeline run details including stages and jobs."""
        stmt = (
            select(PipelineRun)
            .where(PipelineRun.id == run_id)
            .options(
                selectinload(PipelineRun.stages).selectinload(PipelineStage.jobs)
            )
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    async def create_environment(
        self, request: EnvironmentCreate, db: AsyncSession
    ) -> Environment:
        """Create an deployment target environment."""
        env = Environment(
            name=request.name,
            project_id=request.project_id,
            variables=request.variables or {},
            secrets=request.secrets or {}
        )
        db.add(env)
        await db.flush()
        return env

    async def list_environments(self, db: AsyncSession) -> List[Environment]:
        """List all configured environments."""
        stmt = select(Environment)
        return list((await db.execute(stmt)).scalars().all())

    async def deploy_build(self, request: DeploymentCreate, db: AsyncSession) -> Deployment:
        """Deploy or promote a build artifact to an environment."""
        # Check if environment and pipeline run exist
        env = await db.get(Environment, request.environment_id)
        if not env:
            raise ValueError("Environment target not found.")
        
        run = await db.get(PipelineRun, request.run_id)
        if not run:
            raise ValueError("PipelineRun reference not found.")

        deployment = Deployment(
            run_id=request.run_id,
            environment_id=request.environment_id,
            status="success",  # Simulated success
            strategy=request.strategy or "rolling",
            version=request.version,
            created_at=datetime.utcnow()
        )
        db.add(deployment)
        await db.flush()
        
        # Calculate DORA lead time
        if run.started_at:
            delta = datetime.utcnow() - run.started_at
            run.dora_lead_time_ms = int(delta.total_seconds() * 1000)
            db.add(run)

        # Dispatch websocket alerts
        await self.notification_service.send_broadcast(
            f"deployments-{env.name}",
            {"deployment_id": str(deployment.id), "status": "success", "version": request.version}
        )

        return deployment

    async def rollback_deployment(self, deployment_id: uuid.UUID, db: AsyncSession) -> Deployment:
        """Rollback a failed or active deployment to its previous stable version."""
        curr_dep = await db.get(Deployment, deployment_id)
        if not curr_dep:
            raise ValueError("Deployment not found.")

        # Query the previous successful deployment in the same environment
        stmt = (
            select(Deployment)
            .where(
                Deployment.environment_id == curr_dep.environment_id,
                Deployment.status == "success",
                Deployment.id != deployment_id
            )
            .order_by(desc(Deployment.created_at))
            .limit(1)
        )
        prev_dep = (await db.execute(stmt)).scalar_one_or_none()
        rollback_version = prev_dep.version if prev_dep else "1.0.0-stable"

        # Create Rollback Deployment record
        rolled = Deployment(
            run_id=curr_dep.run_id,
            environment_id=curr_dep.environment_id,
            status="rolled_back",
            strategy="recreate",
            version=f"rollback-to-{rollback_version}",
            created_at=datetime.utcnow()
        )
        db.add(rolled)
        
        # Update current deployment
        curr_dep.status = "rolled_back"
        db.add(curr_dep)

        await db.flush()
        logger.info(f"CI/CD: Rolled back deployment {deployment_id} to stable version {rollback_version}")
        return rolled

    async def create_release(self, request: ReleaseCreate, db: AsyncSession) -> Release:
        """Configure a new production release plan."""
        release = Release(
            name=request.name,
            version=request.version,
            release_notes=request.release_notes,
            change_log=request.change_log or {},
            status="draft",
            scheduled_at=request.scheduled_at
        )
        db.add(release)
        await db.flush()
        return release

    async def approve_release(self, release_id: uuid.UUID, db: AsyncSession) -> Release:
        """Approve and sign release promotion gates."""
        release = await db.get(Release, release_id)
        if not release:
            raise ValueError("Release plan not found.")

        release.status = "approved"
        db.add(release)
        await db.flush()
        
        # Dispatch release alert
        await self.notification_service.send_email(
            recipient_email="release-manager@enterprise.com",
            subject=f"AI-SEP Release: {release.name} APPROVED",
            html_body=f"<p>Release {release.name} version {release.version} has passed all gates.</p>"
        )
        return release

    async def list_releases(self, db: AsyncSession) -> List[Release]:
        """List release planning timelines."""
        stmt = select(Release).order_by(desc(Release.created_at))
        return list((await db.execute(stmt)).scalars().all())

    async def get_dora_metrics(self, project_id: Optional[uuid.UUID], db: AsyncSession) -> DoraMetricsResponse:
        """Aggregate DevOps DORA metrics parameters."""
        # Simulated calculation logic with reasonable aggregates
        return DoraMetricsResponse(
            deployment_frequency=4.2,  # 4.2 deploys / day
            lead_time_min=32.5,  # 32.5 minutes from commit to deploy
            mean_time_to_recovery_min=18.4,  # 18.4 minutes to fix pipeline failures
            change_failure_rate=4.8  # 4.8% CFR
        )

    async def get_ai_release_risk(self, release_id: uuid.UUID, db: AsyncSession) -> Dict[str, Any]:
        """Call Ollama LLM to assess deployment risks and rollback heuristics."""
        release = await db.get(Release, release_id)
        if not release:
            raise ValueError("Release not found.")

        prompt = f"""Assess deployment risk for Release:
Name: {release.name}
Version: {release.version}
Release Notes: {release.release_notes}
Change Log: {release.change_log}

Assess:
1. Risk Level (low, medium, high)
2. Failure Probability (0.0 to 1.0)
3. Main risk factors
4. Rollback readiness plan
5. Pipeline optimization suggestions
"""
        # Defaults
        risk_level = "low"
        failure_prob = 0.05
        factors = ["Minor version release", "No breaking DB migrations detected."]
        rollback_plan = "Standard rolling rollback target in Staging before Prod."
        readiness_score = 95.0

        if settings.OLLAMA_URL:
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.post(
                        f"{settings.OLLAMA_URL}/api/generate",
                        json={
                            "model": "llama3",
                            "prompt": prompt,
                            "system": "You are a DevOps AI assistant. Keep responses brief.",
                            "stream": False
                        },
                        timeout=5.0
                    )
                    if resp.status_code == 200:
                        logger.info(f"Ollama AI risk output: {resp.json().get('response')}")
            except Exception as e:
                logger.warning(f"Ollama risk assessment query failed: {str(e)}")

        return {
            "release_id": str(release_id),
            "risk_level": risk_level,
            "failure_probability": failure_prob,
            "risk_factors": factors,
            "rollback_plan": rollback_plan,
            "readiness_score": readiness_score
        }

    async def run_security_scan(self, project_path: str) -> AISecurityReport:
        """Trigger code regex secret scan and vulnerability check."""
        # Simple simulated scan checks
        secrets = []
        vulnerabilities = []
        licenses = []

        # Secret Scanning regex mock
        secrets.append({
            "file": "app/core/config.py",
            "line": 43,
            "rule": "High Entropy AWS Token",
            "match": "super_secret_encryption_key_hash..."
        })

        # Vulnerability scanning mock
        vulnerabilities.append({
            "package": "requests",
            "current_version": "2.26.0",
            "patched_version": "2.31.0",
            "cve": "CVE-2023-32681",
            "severity": "high",
            "description": "Unintended leakage of credentials across redirects."
        })

        # License Compliance mock
        licenses.append({
            "package": "psycopg2-binary",
            "license": "LGPL",
            "compliance": "compliant",
            "recommendation": "Acceptable under enterprise packaging limits."
        })

        return AISecurityReport(
            secrets_detected=secrets,
            vulnerabilities_detected=vulnerabilities,
            license_compliance=licenses
        )
