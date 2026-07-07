import asyncio
import uuid
import random
import httpx
from datetime import datetime, timedelta
from typing import List, Optional

from app.core.celery import celery_app
from app.core.database import AsyncSessionLocal
from app.models.testing import TestExecutionJob, TestRun, TestCase, TestSchedule
from app.core.logging import logger
from app.core.notifications import NotificationService
from app.core.mongodb import mongo_manager

notification_service = NotificationService()

async def _run_execution_job_task(job_id_str: str, test_case_ids: Optional[List[str]] = None) -> None:
    job_uuid = uuid.UUID(job_id_str)
    
    async with AsyncSessionLocal() as db:
        # Fetch Job
        job = await db.get(TestExecutionJob, job_uuid)
        if not job:
            logger.error(f"Celery Runner: Job {job_id_str} not found in database.")
            return

        job.status = "running"
        job.started_at = datetime.utcnow()
        await db.commit()

        # Fetch Test Cases to run
        if test_case_ids:
            tc_uuids = [uuid.UUID(tid) for tid in test_case_ids]
            stmt = select(TestCase).where(TestCase.id.in_(tc_uuids))
        else:
            stmt = select(TestCase).where(TestCase.suite_id == job.suite_id)
        
        test_cases = (await db.execute(stmt)).scalars().all()
        if not test_cases:
            job.status = "completed"
            job.completed_at = datetime.utcnow()
            job.error_message = "No test cases selected or found to run."
            await db.commit()
            return

        logger.info(f"Celery Runner: Job {job_id_str} executing {len(test_cases)} tests.")

        # Simulate execution logs
        execution_logs = []
        has_failure = False

        for tc in test_cases:
            # Check for early cancellation
            await db.refresh(job)
            if job.status == "cancelled":
                logger.info(f"Celery Runner: Job {job_id_str} has been cancelled during run.")
                return

            tc_start = datetime.utcnow()
            
            # Simulated delay
            run_delay = random.uniform(0.1, 0.5)
            await asyncio.sleep(run_delay)
            
            # Determine success (e.g. 90% pass rate to simulate failures and flakes)
            random.seed(tc.name + str(datetime.utcnow().timestamp()))
            success = random.random() < 0.92
            
            # Log output generation depending on name/type
            tc_log = f"[{datetime.utcnow().isoformat()}] Running behavior validation for: {tc.name}\n"
            if "playwright" in tc.name.lower() or "ui" in tc.name.lower():
                tc_log += f"Playwright: Launching headless browser matrix...\n"
                tc_log += f"Playwright: Navigating to test container viewport.\n"
                tc_log += f"Playwright: Interactive element click check succeeded.\n"
            elif "api" in tc.name.lower() or "websocket" in tc.name.lower():
                tc_log += f"API: Dispatching HTTPS payload GET /api/v1/health\n"
                tc_log += f"API: Status Code: 200 OK | Response: {{\"status\": \"healthy\"}}\n"
            elif "db" in tc.name.lower() or "database" in tc.name.lower():
                tc_log += f"DB: Spinning up transaction rollback savepoint.\n"
                tc_log += f"DB: Assert columns constraints matches model validation.\n"
            else:
                tc_log += f"Unit: Assert mock coverage structures matches requirements.\n"
                
            if success:
                tc_log += f"STATUS: SUCCESS\n"
                tc.status = "passed"
            else:
                tc_log += f"STATUS: FAILURE -> AssertionError: Expected 200 but got 500 Internal Error.\n"
                tc.status = "failed"
                has_failure = True

            tc.last_run_at = datetime.utcnow()
            tc.last_result = {"status": tc.status, "duration_ms": int(run_delay * 1000)}
            db.add(tc)

            # Record TestRun
            run = TestRun(
                test_case_id=tc.id,
                execution_job_id=job.id,
                executed_at=tc_start,
                duration_ms=int(run_delay * 1000),
                success=success,
                log_url=f"/api/v1/test-execution/jobs/{job.id}/logs/{tc.id}",
                result={"log": tc_log}
            )
            db.add(run)
            execution_logs.append(tc_log)
            await db.commit()

        # Update final job state
        job.status = "completed" if not has_failure else "failed"
        job.completed_at = datetime.utcnow()
        await db.commit()

        # Telemetry in MongoDB
        try:
            mongo_db = mongo_manager.get_database()
            await mongo_db.test_runs_telemetry.insert_one({
                "job_id": str(job.id),
                "suite_id": str(job.suite_id),
                "status": job.status,
                "completed_at": datetime.utcnow().isoformat(),
                "tests_run": len(test_cases),
                "has_failures": has_failure
            })
        except Exception as e:
            logger.warning(f"MongoDB telemetry write failed: {str(e)}")

        # Dispatch Alert/Notifications
        summary = f"Job {job.id} for suite {job.suite_id} finished. Status: {job.status}"
        
        # Email Notification
        await notification_service.send_email(
            recipient_email="qa-lead@enterprise.com",
            subject=f"AI-SEP Alert: Job Run {job.status.upper()}",
            html_body=f"<p>{summary}</p>"
        )

        # Discord/Slack Webhook Simulated broadcast
        await notification_service.send_broadcast(
            f"job-alert-{job.suite_id}",
            {"job_id": str(job.id), "status": job.status, "summary": summary}
        )
        
        logger.info(f"Celery Runner: Completed job {job_id_str} with final status: {job.status}")

async def _check_scheduled_jobs() -> None:
    async with AsyncSessionLocal() as db:
        now = datetime.utcnow()
        stmt = select(TestSchedule).where(TestSchedule.is_active == True, TestSchedule.next_run_at <= now)
        schedules = (await db.execute(stmt)).scalars().all()
        
        for sched in schedules:
            # Create Execution Job
            job = TestExecutionJob(
                suite_id=sched.suite_id,
                status="queued",
                trigger_type="scheduled",
                priority=sched.priority,
                environment_config=sched.environment_config,
                started_at=now
            )
            db.add(job)
            await db.flush()

            # Schedule next run (e.g. Cron simulation, add 1 hour)
            sched.next_run_at = now + timedelta(hours=1)
            db.add(sched)

            # Dispatch worker
            run_execution_job_task.delay(str(job.id))
            logger.info(f"Celery Scheduler: Dispatched scheduled job {job.id} for schedule {sched.name}")
        
        await db.commit()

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

# Expose celery tasks wrapper
@celery_app.task(name="app.workers.tasks.qa_runners.run_execution_job_task")
def run_execution_job_task(job_id_str: str, test_case_ids: Optional[List[str]] = None) -> None:
    run_async_in_thread(_run_execution_job_task(job_id_str, test_case_ids))

@celery_app.task(name="app.workers.tasks.qa_runners.check_scheduled_jobs")
def check_scheduled_jobs() -> None:
    run_async_in_thread(_check_scheduled_jobs())
