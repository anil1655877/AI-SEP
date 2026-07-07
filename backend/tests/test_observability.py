import pytest
import uuid
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database_init import seed_database_defaults
from app.models.auth import User, Organization
from app.models.agile import Project, Portfolio, Program
from app.models.observability import Metric, AlertRule, Incident, TraceSpan, CentralLog, Dashboard
from app.core.security import create_access_token, get_password_hash

pytestmark = pytest.mark.asyncio

@pytest.fixture(autouse=True)
async def seed_data(db_session: AsyncSession):
    """Seed base permissions before running tests."""
    await seed_database_defaults(db_session)

@pytest.fixture
async def obs_setup(db_session: AsyncSession):
    """Bootstraps observability user context, organization, project, and permissions."""
    # 1. Create Org
    org = Organization(name="Observability Corp", domain="obs.com", status="active")
    db_session.add(org)
    await db_session.flush()

    # 2. Create User
    pwd_hash = get_password_hash("SuperSecureAlerts2026!")
    user = User(
        organization_id=org.id,
        email="ops-admin@obs.com",
        password_hash=pwd_hash,
        first_name="Ops",
        last_name="Admin",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    # 3. Create Project
    portfolio = Portfolio(name="Obs Portfolio", organization_id=org.id)
    db_session.add(portfolio)
    await db_session.flush()

    program = Program(name="Obs Program", portfolio_id=portfolio.id)
    db_session.add(program)
    await db_session.flush()

    project = Project(name="Obs Project", program_id=program.id, status="active")
    db_session.add(project)
    await db_session.flush()
    await db_session.commit()

    # Create Tokens
    token_all = create_access_token({
        "sub": str(user.id),
        "permissions": [
            "monitor.view", "incident.manage", "alert.manage", "dashboard.write"
        ]
    })
    token_none = create_access_token({
        "sub": str(user.id),
        "permissions": []
    })

    return {
        "org": org,
        "user": user,
        "project": project,
        "headers_all": {"Authorization": f"Bearer {token_all}"},
        "headers_none": {"Authorization": f"Bearer {token_none}"}
    }

async def test_async_repository_and_metrics(client: AsyncClient, obs_setup: dict, db_session: AsyncSession):
    """Verifies async BaseRepository operations, metric ingestion, and automated alert rule checks."""
    headers = obs_setup["headers_all"]

    # 1. Create Alert Rule
    rule_payload = {
        "name": "High CPU utilization",
        "metric_name": "system.cpu",
        "threshold": 90.0,
        "comparison": "gt",
        "duration_sec": 60,
        "severity": "critical",
        "is_active": True
    }
    response_rule = await client.post("/api/v1/observability/alert-rules", json=rule_payload, headers=headers)
    assert response_rule.status_code == 200
    rule_data = response_rule.json()
    assert rule_data["metric_name"] == "system.cpu"

    # 2. Ingest Metric below threshold (no alert triggered)
    m1_payload = {
        "name": "system.cpu",
        "value": 45.0,
        "tags": {"host": "test-host"}
    }
    resp_m1 = await client.post("/api/v1/observability/metrics", json=m1_payload, headers=headers)
    assert resp_m1.status_code == 200
    
    incidents_stmt = select(Incident)
    incidents = (await db_session.execute(incidents_stmt)).scalars().all()
    assert len(incidents) == 0

    # 3. Ingest Metric above threshold (triggers alert / incident)
    m2_payload = {
        "name": "system.cpu",
        "value": 95.5,
        "tags": {"host": "test-host"}
    }
    resp_m2 = await client.post("/api/v1/observability/metrics", json=m2_payload, headers=headers)
    assert resp_m2.status_code == 200

    # Verify Incident created
    db_session.expire_all()
    incidents = (await db_session.execute(incidents_stmt)).scalars().all()
    assert len(incidents) == 1
    assert incidents[0].status == "active"
    assert "High CPU utilization" in incidents[0].description

async def test_tracing_and_log_correlation(client: AsyncClient, obs_setup: dict):
    """Verifies tracing span logging, correlation waterfall fetches, and structured central log searches."""
    headers = obs_setup["headers_all"]
    trace_id = "trace-correlation-id-999"

    # 1. Log Trace Spans
    span1 = {
        "trace_id": trace_id,
        "span_id": "span-parent",
        "name": "GET /api/v1/projects",
        "service_name": "gateway",
        "started_at": datetime.utcnow().isoformat(),
        "completed_at": (datetime.utcnow() + timedelta(milliseconds=150)).isoformat(),
        "duration_ms": 150,
        "metadata_json": {"http.status": 200}
    }
    span2 = {
        "trace_id": trace_id,
        "parent_span_id": "span-parent",
        "span_id": "span-child",
        "name": "SELECT * FROM projects",
        "service_name": "db-connector",
        "started_at": datetime.utcnow().isoformat(),
        "completed_at": (datetime.utcnow() + timedelta(milliseconds=40)).isoformat(),
        "duration_ms": 40,
        "metadata_json": {"sql": "select *"}
    }

    resp1 = await client.post("/api/v1/observability/traces", json=span1, headers=headers)
    resp2 = await client.post("/api/v1/observability/traces", json=span2, headers=headers)
    assert resp1.status_code == 200
    assert resp2.status_code == 200

    # 2. Log Centralized log entry with trace correlation
    log_entry = {
        "trace_id": trace_id,
        "service_name": "db-connector",
        "level": "WARNING",
        "message": "Connection Pool peak latency warning.",
        "metadata_json": {"connections": 15}
    }
    resp_log = await client.post("/api/v1/observability/logs", json=log_entry, headers=headers)
    assert resp_log.status_code == 200

    # 3. Retrieve trace waterfall correlation
    resp_wf = await client.get(f"/api/v1/observability/traces/{trace_id}", headers=headers)
    assert resp_wf.status_code == 200
    wf = resp_wf.json()
    assert len(wf) == 2
    assert wf[0]["span_id"] == "span-parent"

    # 4. Search central logs
    resp_logs_search = await client.get(f"/api/v1/observability/logs?trace_id={trace_id}", headers=headers)
    assert resp_logs_search.status_code == 200
    logs = resp_logs_search.json()
    assert len(logs) == 1
    assert logs[0]["level"] == "WARNING"

async def test_incident_lifecyle_and_aiops(client: AsyncClient, obs_setup: dict, db_session: AsyncSession):
    """Verifies incident state changes (acknowledging, resolving) and AIOps Ollama root-cause analysis."""
    headers = obs_setup["headers_all"]

    # 1. Seed active incident
    incident = Incident(
        title="Database lock timeout",
        description="Write contention on table projects",
        severity="critical",
        status="active"
    )
    db_session.add(incident)
    await db_session.commit()

    # 2. Acknowledge Incident
    resp_ack = await client.post(f"/api/v1/observability/incidents/{incident.id}/acknowledge", headers=headers)
    assert resp_ack.status_code == 200
    assert resp_ack.json()["status"] == "acknowledged"

    # 3. AIOps Diagnosis
    resp_ai = await client.post(f"/api/v1/observability/ai/diagnose-incident?incident_id={incident.id}", headers=headers)
    assert resp_ai.status_code == 200
    ai_data = resp_ai.json()
    assert ai_data["incident_id"] == str(incident.id)
    assert "predicted_root_cause" in ai_data
    assert len(ai_data["auto_remediation_suggestions"]) >= 1

    # 4. Resolve Incident
    resp_res = await client.post(f"/api/v1/observability/incidents/{incident.id}/resolve", headers=headers)
    assert resp_res.status_code == 200
    assert resp_res.json()["status"] == "resolved"

async def test_observability_rbac_restrictions(client: AsyncClient, obs_setup: dict):
    """Asserts that requests lacking Observability permissions return HTTP 403 Forbidden."""
    headers = obs_setup["headers_none"]

    m_payload = {
        "name": "system.cpu",
        "value": 12.0
    }
    response = await client.post("/api/v1/observability/metrics", json=m_payload, headers=headers)
    assert response.status_code == 403
