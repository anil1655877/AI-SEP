import pytest
import uuid
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database_init import seed_database_defaults
from app.models.auth import User, Organization
from app.models.agile import Repository
from app.models.testing import TestSuite, TestCase, TestRun, TestExecutionJob, TestSchedule
from app.core.security import create_access_token, get_password_hash

pytestmark = pytest.mark.asyncio

@pytest.fixture(autouse=True)
async def seed_data(db_session: AsyncSession):
    """Seed base permissions before running tests."""
    await seed_database_defaults(db_session)

@pytest.fixture
async def test_setup(db_session: AsyncSession):
    """Bootstraps organization, user, repository, suite, and test cases."""
    # 1. Create Organization
    org = Organization(
        name="Enterprise Quality Corp",
        domain="eqc.com",
        status="active"
    )
    db_session.add(org)
    await db_session.flush()

    # 2. Create User
    pwd_hash = get_password_hash("SuperSecurePass2026!")
    user = User(
        organization_id=org.id,
        email="qa-architect@eqc.com",
        password_hash=pwd_hash,
        first_name="Quality",
        last_name="Architect",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    # 3. Create Repository
    repo = Repository(
        name="eqc-core-app",
        url="git@github.com:eqc/eqc-core-app.git",
        project_id=None
    )
    db_session.add(repo)
    await db_session.flush()

    # 4. Create TestSuite
    suite = TestSuite(
        name="Enterprise API & UI Test Suite",
        description="Comprehensive platform test suite mapping unit, integration, and UI tests.",
        repository_id=repo.id,
        created_by_id=user.id
    )
    db_session.add(suite)
    await db_session.flush()

    # 5. Create TestCases
    tcs = [
        TestCase(suite_id=suite.id, name="test_api_auth_token_exchange", status="passed"),
        TestCase(suite_id=suite.id, name="test_ui_playwright_dashboard_charts", status="failed"),
        TestCase(suite_id=suite.id, name="test_websocket_live_alerts", status="flaky"),
        TestCase(suite_id=suite.id, name="test_db_migration_rollback_safety", status="passed")
    ]
    for tc in tcs:
        db_session.add(tc)
    await db_session.flush()
    await db_session.commit()

    # Generate Auth Tokens
    token_all = create_access_token({
        "sub": str(user.id),
        "permissions": ["test.execute", "test.schedule", "test.cancel", "report.view", "analytics.view"]
    })
    token_none = create_access_token({
        "sub": str(user.id),
        "permissions": []
    })

    return {
        "org": org,
        "user": user,
        "repo": repo,
        "suite": suite,
        "test_cases": tcs,
        "headers_all": {"Authorization": f"Bearer {token_all}"},
        "headers_none": {"Authorization": f"Bearer {token_none}"}
    }

async def test_trigger_execution_success(client: AsyncClient, test_setup: dict, db_session: AsyncSession):
    """Verifies that an execution job triggers successfully under correct authorization."""
    suite = test_setup["suite"]
    headers = test_setup["headers_all"]
    tcs = test_setup["test_cases"]

    payload = {
        "suite_id": str(suite.id),
        "test_case_ids": [str(tc.id) for tc in tcs],
        "environment_config": {
            "browser": "firefox",
            "os": "ubuntu",
            "python_version": "3.11",
            "node_version": "20",
            "env_vars": {"DEBUG": "true"},
            "secrets": {"API_KEY": "secured_hash"}
        },
        "trigger_type": "manual",
        "priority": "high"
    }

    response = await client.post("/api/v1/test-execution/run", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["suite_id"] == str(suite.id)
    assert data["status"] == "queued"
    assert data["trigger_type"] == "manual"
    assert data["priority"] == "high"

async def test_trigger_execution_rbac_denied(client: AsyncClient, test_setup: dict):
    """Asserts that requests lacking the test.execute permission return 403 Forbidden."""
    suite = test_setup["suite"]
    headers = test_setup["headers_none"]

    payload = {
        "suite_id": str(suite.id),
        "trigger_type": "manual"
    }

    response = await client.post("/api/v1/test-execution/run", json=payload, headers=headers)
    assert response.status_code == 403

async def test_get_job_status_and_cancellation(client: AsyncClient, test_setup: dict, db_session: AsyncSession):
    """Asserts job state retrieval and cancel workflow."""
    suite = test_setup["suite"]
    headers = test_setup["headers_all"]

    # 1. Seed active job
    job = TestExecutionJob(
        suite_id=suite.id,
        status="running",
        trigger_type="manual",
        priority="medium"
    )
    db_session.add(job)
    await db_session.commit()

    # 2. Retrieve job status
    resp_get = await client.get(f"/api/v1/test-execution/jobs/{job.id}", headers=headers)
    assert resp_get.status_code == 200
    assert resp_get.json()["status"] == "running"

    # 3. Cancel job
    resp_cancel = await client.post(f"/api/v1/test-execution/jobs/{job.id}/cancel", headers=headers)
    assert resp_cancel.status_code == 200
    assert resp_cancel.json()["status"] == "cancelled"

    # Verify state in DB
    await db_session.refresh(job)
    assert job.status == "cancelled"

async def test_schedules_crud(client: AsyncClient, test_setup: dict, db_session: AsyncSession):
    """Asserts scheduling configurations creations, lists, and deletions."""
    suite = test_setup["suite"]
    headers = test_setup["headers_all"]

    payload = {
        "suite_id": str(suite.id),
        "name": "Nightly Regression Suite",
        "cron_expression": "0 0 * * *",
        "priority": "high",
        "timeout_seconds": 1800,
        "is_active": True
    }

    # 1. Create Schedule
    response = await client.post("/api/v1/test-execution/schedules", json=payload, headers=headers)
    assert response.status_code == 200
    sched_data = response.json()
    assert sched_data["name"] == "Nightly Regression Suite"
    assert sched_data["cron_expression"] == "0 0 * * *"

    # 2. List Schedules
    list_resp = await client.get("/api/v1/test-execution/schedules", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1

    # 3. Delete Schedule
    del_resp = await client.delete(f"/api/v1/test-execution/schedules/{sched_data['id']}", headers=headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["status"] == "deleted"

async def test_analytics_aggregations(client: AsyncClient, test_setup: dict):
    """Asserts quality dashboards and analytics metrics."""
    suite = test_setup["suite"]
    headers = test_setup["headers_all"]

    response = await client.get(f"/api/v1/test-execution/analytics?suite_id={suite.id}", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "pass_fail_trends" in data
    assert "flaky_tests" in data
    assert "failure_clusters" in data
    assert len(data["pass_fail_trends"]) == 7

async def test_ai_quality_diagnostics(client: AsyncClient, test_setup: dict, db_session: AsyncSession):
    """Asserts AI readiness score computation and failure predictions."""
    suite = test_setup["suite"]
    tc = test_setup["test_cases"][0]
    headers = test_setup["headers_all"]

    # 1. AI Readiness
    resp_readiness = await client.get(f"/api/v1/test-execution/ai/readiness/{suite.id}", headers=headers)
    assert resp_readiness.status_code == 200
    assert "readiness_score" in resp_readiness.json()
    assert "quality_score" in resp_readiness.json()

    # 2. Seed a failed TestRun for Failure Analysis
    run = TestRun(
        test_case_id=tc.id,
        executed_at=datetime.utcnow(),
        success=False,
        result={"error": "AssertionError: Expected 200 but got 500"}
    )
    db_session.add(run)
    await db_session.commit()

    # 3. AI Failure Analysis
    resp_analysis = await client.post(f"/api/v1/test-execution/ai/analyze-failure/{run.id}", headers=headers)
    assert resp_analysis.status_code == 200
    data = resp_analysis.json()
    assert data["run_id"] == str(run.id)
    assert "root_cause" in data
    assert "retry_recommendation" in data

async def test_reports_exports(client: AsyncClient, test_setup: dict):
    """Asserts report conversions and file downloads."""
    suite = test_setup["suite"]
    headers = test_setup["headers_all"]

    # 1. CSV
    resp_csv = await client.get(f"/api/v1/test-execution/reports/{suite.id}/export?format=csv", headers=headers)
    assert resp_csv.status_code == 200
    assert "text/csv" in resp_csv.headers["content-type"]

    # 2. HTML
    resp_html = await client.get(f"/api/v1/test-execution/reports/{suite.id}/export?format=html", headers=headers)
    assert resp_html.status_code == 200
    assert "text/html" in resp_html.headers["content-type"]

    # 3. PDF
    resp_pdf = await client.get(f"/api/v1/test-execution/reports/{suite.id}/export?format=pdf", headers=headers)
    assert resp_pdf.status_code == 200
    assert "application/pdf" in resp_pdf.headers["content-type"]
