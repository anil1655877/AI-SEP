import pytest
import uuid
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database_init import seed_database_defaults
from app.models.auth import User, Organization
from app.models.agile import Repository, Project
from app.models.devops import Pipeline, PipelineRun, PipelineStage, PipelineJob, Environment, Deployment, Release
from app.core.security import create_access_token, get_password_hash

pytestmark = pytest.mark.asyncio

@pytest.fixture(autouse=True)
async def seed_data(db_session: AsyncSession):
    """Seed base permissions before running tests."""
    await seed_database_defaults(db_session)

@pytest.fixture
async def devops_setup(db_session: AsyncSession):
    """Bootstraps devops context: user, organization, repository, project, and environment."""
    # 1. Create Organization
    org = Organization(
        name="Enterprise Devops Corp",
        domain="edc.com",
        status="active"
    )
    db_session.add(org)
    await db_session.flush()

    # 2. Create User
    pwd_hash = get_password_hash("SuperDevopsPass2026!")
    user = User(
        organization_id=org.id,
        email="devops-engineer@edc.com",
        password_hash=pwd_hash,
        first_name="Dev",
        last_name="Ops",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    # 3. Create Repository
    repo = Repository(
        name="edc-frontend-build",
        url="git@github.com:edc/edc-frontend-build.git",
        project_id=None
    )
    db_session.add(repo)
    await db_session.flush()

    # 4. Create Project
    # Load program or mock it
    # We can create a dummy program or bypass if project doesn't strictly validate program FK in SQLite (it is a nullable GUID in schema but wait, program_id is nullable=False in agile.py!). Let's check agile.py:
    # program_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("programs.id", ondelete="CASCADE"), nullable=False)
    # Ah! program_id is nullable=False, so we must first create a Portfolio and Program! Let's do that cleanly.
    from app.models.agile import Portfolio, Program
    portfolio = Portfolio(
        name="EDC Core Portfolio",
        organization_id=org.id
    )
    db_session.add(portfolio)
    await db_session.flush()

    program = Program(
        name="EDC Core Program",
        portfolio_id=portfolio.id
    )
    db_session.add(program)
    await db_session.flush()

    project = Project(
        name="EDC React Dashboard",
        program_id=program.id,
        status="active"
    )
    db_session.add(project)
    await db_session.flush()

    # 5. Create Environments
    dev_env = Environment(name="Development", project_id=project.id, variables={"ENV": "dev"}, secrets={"API_KEY": "dev_secret"})
    prod_env = Environment(name="Production", project_id=project.id, variables={"ENV": "prod"}, secrets={"API_KEY": "prod_secret"})
    db_session.add(dev_env)
    db_session.add(prod_env)
    await db_session.flush()
    await db_session.commit()

    # Generate Auth Tokens
    token_all = create_access_token({
        "sub": str(user.id),
        "permissions": [
            "pipeline.create", "pipeline.edit", "pipeline.execute", "pipeline.delete",
            "deployment.create", "deployment.rollback", "release.manage"
        ]
    })
    token_none = create_access_token({
        "sub": str(user.id),
        "permissions": []
    })

    return {
        "org": org,
        "user": user,
        "repo": repo,
        "project": project,
        "dev_env": dev_env,
        "prod_env": prod_env,
        "headers_all": {"Authorization": f"Bearer {token_all}"},
        "headers_none": {"Authorization": f"Bearer {token_none}"}
    }

async def test_pipelines_crud_and_execution(client: AsyncClient, devops_setup: dict, db_session: AsyncSession):
    """Verifies pipeline registration and triggering of background Celery execution task."""
    repo = devops_setup["repo"]
    headers = devops_setup["headers_all"]

    yaml_config = """
stages:
  - Build
  - Test
  - Security
  - Deploy
jobs:
  Build:
    - name: install-deps
      script: npm ci && npm run build
  Test:
    - name: run-unit-tests
      script: npm run test
  Security:
    - name: audit-secrets
      script: scan-secrets
  Deploy:
    - name: deploy-k8s
      script: kubectl apply -f deployment.yaml
"""

    payload = {
        "repository_id": str(repo.id),
        "name": "Frontend Build Pipeline",
        "yaml_config": yaml_config
    }

    # 1. Create Pipeline
    response = await client.post("/api/v1/devops/pipelines", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Frontend Build Pipeline"
    assert "id" in data
    pipeline_id = data["id"]

    # 2. Trigger Execution (Eager task)
    resp_exec = await client.post(f"/api/v1/devops/pipelines/{pipeline_id}/execute?branch=main", headers=headers)
    assert resp_exec.status_code == 200
    run_data = resp_exec.json()
    assert run_data["pipeline_id"] == pipeline_id
    assert run_data["status"] == "success"  # Because Celery runs synchronously and successfully completes
    assert run_data["branch"] == "main"
    assert len(run_data["stages"]) == 4

    # 3. Retrieve run details
    resp_details = await client.get(f"/api/v1/devops/pipelines/runs/{run_data['id']}", headers=headers)
    assert resp_details.status_code == 200
    details = resp_details.json()
    assert details["status"] == "success"
    assert "--- Stage: Build ---" in details["logs"]

async def test_deployments_and_promotions(client: AsyncClient, devops_setup: dict, db_session: AsyncSession):
    """Asserts environment mapping and promotional deployment triggers."""
    headers = devops_setup["headers_all"]
    repo = devops_setup["repo"]
    dev_env = devops_setup["dev_env"]

    # 1. Seed Pipeline and Run
    pipeline = Pipeline(repository_id=repo.id, name="Deploy Pipe", yaml_config="stages: []", is_active=True)
    db_session.add(pipeline)
    await db_session.flush()

    run = PipelineRun(pipeline_id=pipeline.id, commit_sha="abcdef", branch="main", status="success", started_at=datetime.utcnow())
    db_session.add(run)
    await db_session.commit()

    payload = {
        "run_id": str(run.id),
        "environment_id": str(dev_env.id),
        "strategy": "rolling",
        "version": "1.2.0-rc1"
    }

    # 2. Promote deployment
    response = await client.post("/api/v1/devops/deployments", json=payload, headers=headers)
    assert response.status_code == 200
    dep_data = response.json()
    assert dep_data["status"] == "success"
    assert dep_data["version"] == "1.2.0-rc1"
    
    # 3. Rollback deployment
    resp_roll = await client.post(f"/api/v1/devops/deployments/{dep_data['id']}/rollback", headers=headers)
    assert resp_roll.status_code == 200
    assert resp_roll.json()["status"] == "rolled_back"
    assert "rollback-to-" in resp_roll.json()["version"]

async def test_release_management_and_approvals(client: AsyncClient, devops_setup: dict):
    """Asserts release creation, approval gates, and rollback calendar mappings."""
    headers = devops_setup["headers_all"]

    payload = {
        "name": "Summer Release 2026",
        "version": "1.2.0",
        "release_notes": "Added CI/CD visual builder and security regex scanners.",
        "change_log": {"commits": ["feat: add docker scans", "fix: sqlite concurrency"]},
        "scheduled_at": (datetime.utcnow() + timedelta(days=2)).isoformat()
    }

    # 1. Create Release Plan
    response = await client.post("/api/v1/devops/releases", json=payload, headers=headers)
    assert response.status_code == 200
    rel = response.json()
    assert rel["status"] == "draft"
    assert rel["version"] == "1.2.0"

    # 2. Approve Release
    resp_app = await client.post(f"/api/v1/devops/releases/{rel['id']}/approve", headers=headers)
    assert resp_app.status_code == 200
    assert resp_app.json()["status"] == "approved"

    # 3. AI Release Risk Prediction
    resp_ai = await client.post(f"/api/v1/devops/ai/release-risk?release_id={rel['id']}", headers=headers)
    assert resp_ai.status_code == 200
    ai_data = resp_ai.json()
    assert ai_data["release_id"] == rel["id"]
    assert "risk_level" in ai_data
    assert "readiness_score" in ai_data

async def test_security_scanners(client: AsyncClient, devops_setup: dict):
    """Verifies dependency scanning, secret pattern detection, and license compliances."""
    headers = devops_setup["headers_all"]

    response = await client.post("/api/v1/devops/security/scan?project_path=d:/AI-SEP", headers=headers)
    assert response.status_code == 200
    scan = response.json()
    assert "secrets_detected" in scan
    assert "vulnerabilities_detected" in scan
    assert "license_compliance" in scan
    assert len(scan["secrets_detected"]) >= 1
    assert len(scan["vulnerabilities_detected"]) >= 1

async def test_dora_analytics(client: AsyncClient, devops_setup: dict):
    """Asserts DORA metrics retrieval."""
    headers = devops_setup["headers_all"]

    response = await client.get("/api/v1/devops/analytics/dora", headers=headers)
    assert response.status_code == 200
    dora = response.json()
    assert "deployment_frequency" in dora
    assert "lead_time_min" in dora
    assert "mean_time_to_recovery_min" in dora

async def test_devops_rbac_denied(client: AsyncClient, devops_setup: dict):
    """Asserts that requests lacking DevOps permissions return 403 Forbidden."""
    repo = devops_setup["repo"]
    headers = devops_setup["headers_none"]

    payload = {
        "repository_id": str(repo.id),
        "name": "Pipeline",
        "yaml_config": "stages: []"
    }

    response = await client.post("/api/v1/devops/pipelines", json=payload, headers=headers)
    assert response.status_code == 403
