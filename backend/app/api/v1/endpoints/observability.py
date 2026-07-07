import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.rbac import get_current_active_user, require_permission
from app.schemas.observability import (
    MetricCreate,
    MetricResponse,
    AlertRuleCreate,
    AlertRuleResponse,
    IncidentResponse,
    TraceSpanCreate,
    TraceSpanResponse,
    CentralLogCreate,
    CentralLogResponse,
    DashboardCreate,
    DashboardResponse,
    AIOpsIncidentDiagnosis,
)
from app.repositories.observability import (
    MetricRepository,
    AlertRuleRepository,
    IncidentRepository,
    TraceSpanRepository,
    CentralLogRepository,
    DashboardRepository,
)
from app.services.observability import MonitoringService, AlertingService, IncidentService, AnalyticsService, AIOpsService
from app.models.observability import Metric, AlertRule, Incident, TraceSpan, CentralLog, Dashboard

router = APIRouter(prefix="/observability", tags=["Observability, Tracing & Logs"])

# Dependency Providers
def get_monitoring_service(db: AsyncSession = Depends(get_db)) -> MonitoringService:
    return MonitoringService(MetricRepository(db))

def get_alerting_service(db: AsyncSession = Depends(get_db)) -> AlertingService:
    return AlertingService(AlertRuleRepository(db))

def get_incident_service(db: AsyncSession = Depends(get_db)) -> IncidentService:
    return IncidentService(IncidentRepository(db))

def get_analytics_service(db: AsyncSession = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(DashboardRepository(db))

def get_aiops_service(db: AsyncSession = Depends(get_db)) -> AIOpsService:
    return AIOpsService(IncidentRepository(db))

@router.post("/metrics", response_model=MetricResponse, dependencies=[Depends(require_permission("monitor.view"))])
async def ingest_metric(
    request: MetricCreate,
    db: AsyncSession = Depends(get_db),
    service: MonitoringService = Depends(get_monitoring_service),
):
    """Ingest a time-series metric."""
    try:
        metric = await service.ingest_metric(request.name, request.value, request.tags or {}, db)
        await db.commit()
        return metric
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/metrics", response_model=List[MetricResponse], dependencies=[Depends(require_permission("monitor.view"))])
async def list_metrics(
    name: str = Query(...),
    hours: int = Query(1),
    service: MonitoringService = Depends(get_monitoring_service),
):
    """Query time-series metric history."""
    return await service.get_metrics_by_name(name, hours)

@router.post("/alert-rules", response_model=AlertRuleResponse, dependencies=[Depends(require_permission("alert.manage"))])
async def create_alert_rule(
    request: AlertRuleCreate,
    db: AsyncSession = Depends(get_db),
    service: AlertingService = Depends(get_alerting_service),
):
    """Configure a warning/critical threshold alert rule."""
    try:
        rule = await service.create_new(request.dict())
        await db.commit()
        return rule
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/alert-rules", response_model=List[AlertRuleResponse], dependencies=[Depends(require_permission("monitor.view"))])
async def list_alert_rules(
    service: AlertingService = Depends(get_alerting_service),
):
    """List all alert rules."""
    return await service.list_all()

@router.get("/incidents", response_model=List[IncidentResponse], dependencies=[Depends(require_permission("monitor.view"))])
async def list_active_incidents(
    service: IncidentService = Depends(get_incident_service),
):
    """List active system incidents."""
    return await service.list_active_incidents()

@router.post("/incidents/{id}/acknowledge", response_model=IncidentResponse, dependencies=[Depends(require_permission("incident.manage"))])
async def acknowledge_incident(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    service: IncidentService = Depends(get_incident_service),
):
    """Acknowledge an active incident."""
    try:
        incident = await service.acknowledge_incident(id)
        await db.commit()
        return incident
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/incidents/{id}/resolve", response_model=IncidentResponse, dependencies=[Depends(require_permission("incident.manage"))])
async def resolve_incident(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    service: IncidentService = Depends(get_incident_service),
):
    """Resolve an incident."""
    try:
        incident = await service.resolve_incident(id)
        await db.commit()
        return incident
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/traces", response_model=TraceSpanResponse, dependencies=[Depends(require_permission("monitor.view"))])
async def create_trace_span(
    request: TraceSpanCreate,
    db: AsyncSession = Depends(get_db),
):
    """Log a tracing span."""
    span = TraceSpan(**request.dict())
    db.add(span)
    await db.commit()
    return span

@router.get("/traces/{trace_id}", response_model=List[TraceSpanResponse], dependencies=[Depends(require_permission("monitor.view"))])
async def get_trace_waterfall(
    trace_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve service span correlation waterfall."""
    stmt = select(TraceSpan).where(TraceSpan.trace_id == trace_id).order_by(TraceSpan.started_at)
    return list((await db.execute(stmt)).scalars().all())

@router.post("/logs", response_model=CentralLogResponse, dependencies=[Depends(require_permission("monitor.view"))])
async def write_log(
    request: CentralLogCreate,
    db: AsyncSession = Depends(get_db),
):
    """Index structured application logs."""
    log = CentralLog(**request.dict())
    db.add(log)
    await db.commit()
    return log

@router.get("/logs", response_model=List[CentralLogResponse], dependencies=[Depends(require_permission("monitor.view"))])
async def search_logs(
    level: Optional[str] = Query(None),
    service_name: Optional[str] = Query(None),
    trace_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Search central structured logs."""
    stmt = select(CentralLog)
    if level:
        stmt = stmt.where(CentralLog.level == level)
    if service_name:
        stmt = stmt.where(CentralLog.service_name == service_name)
    if trace_id:
        stmt = stmt.where(CentralLog.trace_id == trace_id)
    stmt = stmt.order_by(desc(CentralLog.timestamp)).limit(100)
    return list((await db.execute(stmt)).scalars().all())

@router.post("/dashboards", response_model=DashboardResponse, dependencies=[Depends(require_permission("dashboard.write"))])
async def create_dashboard(
    request: DashboardCreate,
    db: AsyncSession = Depends(get_db),
    service: AnalyticsService = Depends(get_analytics_service),
):
    """Configure a custom analytical dashboard layout."""
    try:
        dashboard = await service.create_new(request.dict())
        await db.commit()
        return dashboard
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dashboards", response_model=List[DashboardResponse], dependencies=[Depends(require_permission("monitor.view"))])
async def list_dashboards(
    service: AnalyticsService = Depends(get_analytics_service),
):
    """List dashboards."""
    return await service.list_all()

@router.post("/ai/diagnose-incident", response_model=AIOpsIncidentDiagnosis)
async def diagnose_incident(
    incident_id: uuid.UUID = Query(...),
    service: AIOpsService = Depends(get_aiops_service),
):
    """AIOps root-cause failure evaluation of incidents using Ollama."""
    try:
        return await service.diagnose_incident(incident_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
