import asyncio
import uuid
import random
import yaml
from datetime import datetime
from typing import List, Optional

from app.core.celery import celery_app
from app.core.database import AsyncSessionLocal
from app.models.devops import Pipeline, PipelineRun, PipelineStage, PipelineJob
from app.core.logging import logger
from app.core.notifications import NotificationService
from app.core.mongodb import mongo_manager

notification_service = NotificationService()

async def _run_pipeline_task(run_id_str: str) -> None:
    run_uuid = uuid.UUID(run_id_str)
    
    async with AsyncSessionLocal() as db:
        # 1. Fetch Run and Pipeline
        run = await db.get(PipelineRun, run_uuid)
        if not run:
            logger.error(f"DevOps Runner: Run {run_id_str} not found in database.")
            return

        pipeline = await db.get(Pipeline, run.pipeline_id)
        if not pipeline:
            logger.error(f"DevOps Runner: Pipeline {run.pipeline_id} not found.")
            return

        run.status = "running"
        run.started_at = datetime.utcnow()
        await db.commit()

        # 2. Parse YAML configurations
        try:
            config = yaml.safe_load(pipeline.yaml_config) or {}
        except Exception:
            config = {}

        # Default fallback structure if config is empty
        stages_config = config.get("stages", ["Build", "Test", "Security", "Deploy"])
        jobs_config = config.get("jobs", {
            "Build": [{"name": "compile-packages", "script": "npm install && npm run build"}],
            "Test": [{"name": "backend-unit-tests", "script": "pytest tests/"}],
            "Security": [{"name": "secret-scanning", "script": "scan-secrets --path ."}],
            "Deploy": [{"name": "rolling-deploy", "script": "helm upgrade --install app ./charts"}]
        })

        run_logs = f"[INFO] CI/CD Pipeline execution initialized at {datetime.utcnow().isoformat()}\n"
        run_logs += f"[INFO] Commit SHA: {run.commit_sha} | Branch: {run.branch}\n"
        run_logs += "[INFO] Initializing virtual build engine...\n"
        
        has_failure = False

        # 3. Process Stages
        for idx, stage_name in enumerate(stages_config):
            # Create Stage
            stage = PipelineStage(
                run_id=run.id,
                name=stage_name,
                status="running",
                position=idx
            )
            db.add(stage)
            await db.flush()

            run_logs += f"\n--- Stage: {stage_name} ---\n"
            stage_jobs = jobs_config.get(stage_name, [{"name": f"run-{stage_name.lower()}", "script": "echo 'running stage'"}])
            
            stage_failed = False

            for j_config in stage_jobs:
                j_name = j_config.get("name", "job")
                j_script = j_config.get("script", "echo 1")

                # Create Job
                job = PipelineJob(
                    stage_id=stage.id,
                    name=j_name,
                    status="running"
                )
                db.add(job)
                await db.flush()

                run_logs += f"[JOB] Starting job: {j_name}\n"
                
                # Simulate script run delay
                delay = random.uniform(0.2, 0.6)
                await asyncio.sleep(delay)

                # Simulated run logs depending on compiler
                job_logs = f"Executing: {j_script}\n"
                if "compile" in j_name or "build" in j_name:
                    job_logs += "Vite v8.1.3 compiling client environment...\n"
                    job_logs += "transforming modules...\n"
                    job_logs += "Built successfully in 1.01s.\n"
                elif "test" in j_name:
                    job_logs += "collected 22 items\n"
                    job_logs += "tests/test_auth.py ........ [ 36%]\n"
                    job_logs += "tests/test_execution.py ....... [ 68%]\n"
                    job_logs += "tests/test_foundation.py ....... [ 100%]\n"
                    job_logs += "22 passed in 17.83s.\n"
                elif "security" in j_name or "scan" in j_name:
                    job_logs += "Scanning credentials entropy...\n"
                    job_logs += "[WARNING] Secret token found in configs!\n"
                elif "deploy" in j_name:
                    job_logs += "Connecting to Kubernetes cluster api...\n"
                    job_logs += "Deploying helm values rolling update...\n"

                job_logs += "STATUS: SUCCESS\n"
                
                job.status = "success"
                job.logs = job_logs
                job.duration_ms = int(delay * 1000)
                db.add(job)
                
                run_logs += job_logs
                await db.commit()

            # Update Stage
            stage.status = "success" if not stage_failed else "failed"
            db.add(stage)
            await db.commit()

        # 4. Finalize Pipeline Run
        run.status = "success" if not has_failure else "failed"
        run.completed_at = datetime.utcnow()
        run.logs = run_logs
        db.add(run)
        await db.commit()

        # Telemetry in MongoDB
        try:
            mongo_db = mongo_manager.get_database()
            await mongo_db.pipeline_runs_telemetry.insert_one({
                "run_id": str(run.id),
                "pipeline_id": str(run.pipeline_id),
                "status": run.status,
                "completed_at": datetime.utcnow().isoformat(),
                "branch": run.branch,
                "stages_count": len(stages_config)
            })
        except Exception as e:
            logger.warning(f"MongoDB pipeline telemetry write failed: {str(e)}")

        # Dispatch Alert/Notifications
        summary = f"Pipeline Run {run.id} finished with status: {run.status}"
        
        # Email Notification
        await notification_service.send_email(
            recipient_email="devops-lead@enterprise.com",
            subject=f"AI-SEP CI/CD Alert: Build {run.status.upper()}",
            html_body=f"<p>{summary}</p>"
        )

        # Discord/Slack Webhook Simulated broadcast
        await notification_service.send_broadcast(
            f"pipeline-alert-{run.pipeline_id}",
            {"run_id": str(run.id), "status": run.status, "summary": summary}
        )
        
        logger.info(f"DevOps Runner: Completed pipeline run {run_id_str} with final status: {run.status}")

import threading
from concurrent.futures import Future

def run_async_in_thread(coro):
    fut = Future()
    def target():
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            res = loop.run_until_complete(coro)
            fut.set_result(res)
        except Exception as e:
            fut.set_exception(e)
        finally:
            loop.close()
    t = threading.Thread(target=target)
    t.start()
    t.join()
    return fut.result()

# Expose celery task wrapper
@celery_app.task(name="app.workers.tasks.devops.run_pipeline_task")
def run_pipeline_task(run_id_str: str) -> None:
    run_async_in_thread(_run_pipeline_task(run_id_str))
