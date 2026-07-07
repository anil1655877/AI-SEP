import asyncio
import random
from datetime import datetime
from app.core.celery import celery_app
from app.core.database import AsyncSessionLocal
from app.repositories.observability import MetricRepository
from app.services.observability import MonitoringService
from app.core.logging import logger
from app.core.mongodb import mongo_manager

async def _collect_system_telemetry() -> None:
    """Simulate collection of time-series resource and application metrics."""
    async with AsyncSessionLocal() as db:
        repo = MetricRepository(db)
        service = MonitoringService(repo)

        # Ingest Resource metrics
        cpu = random.uniform(20.0, 95.0)
        ram = random.uniform(40.0, 90.0)
        disk = random.uniform(60.0, 85.0)
        latency = random.uniform(10.0, 450.0)
        throughput = random.randint(50, 600)

        await service.ingest_metric("system.cpu", cpu, {"host": "prod-api-01"}, db)
        await service.ingest_metric("system.ram", ram, {"host": "prod-api-01"}, db)
        await service.ingest_metric("system.disk", disk, {"host": "prod-api-01"}, db)
        await service.ingest_metric("api.response_time", latency, {"route": "/api/v1/auth/login"}, db)
        await service.ingest_metric("api.throughput", float(throughput), {"route": "/api/v1/auth/login"}, db)
        
        # Commit sessions
        await db.commit()

        # Telemetry in MongoDB
        try:
            mongo_db = mongo_manager.get_database()
            await mongo_db.system_metrics_telemetry.insert_one({
                "timestamp": datetime.utcnow().isoformat(),
                "cpu": cpu,
                "ram": ram,
                "disk": disk,
                "api_latency_ms": latency,
                "api_throughput": throughput
            })
        except Exception as e:
            logger.warning(f"MongoDB metric telemetry write failed: {str(e)}")

        logger.info(f"Observability Collector: Telemetry stats ingested. CPU: {cpu:.1f}%, API Latency: {latency:.1f}ms")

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

@celery_app.task(name="app.workers.tasks.telemetry_collector.collect_system_telemetry")
def collect_system_telemetry() -> None:
    run_async_in_thread(_collect_system_telemetry())
