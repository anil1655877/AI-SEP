import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.auth import Permission, Role, role_permissions
from app.core.logging import logger

DEFAULT_PERMISSIONS = [
    {"name": "org:write", "description": "Modify Organization settings"},
    {"name": "org:billing", "description": "Modify Billing configurations"},
    {"name": "project:write", "description": "Create/Edit projects"},
    {"name": "project:delete", "description": "Delete projects"},
    {"name": "sprint:write", "description": "Manage sprints and backlog"},
    {"name": "repo:write", "description": "Connect VCS git repositories"},
    {"name": "repo:read", "description": "View VCS codebase file tree"},
    {"name": "ai:review", "description": "Trigger automated AI reviews"},
    {"name": "test:write", "description": "Write and manage test cases"},
    {"name": "test:execute", "description": "Trigger test execution pipelines"},
    {"name": "infra:write", "description": "Deploy applications"},
    {"name": "audit:read", "description": "View organization audits log"},
    {"name": "test.execute", "description": "Trigger automated test execution"},
    {"name": "test.schedule", "description": "Manage scheduled test executions"},
    {"name": "test.cancel", "description": "Cancel active test runs"},
    {"name": "report.view", "description": "View test reports and downloads"},
    {"name": "analytics.view", "description": "View quality dashboards and analytics"},
    {"name": "pipeline.create", "description": "Create DevOps pipelines"},
    {"name": "pipeline.edit", "description": "Edit DevOps pipelines"},
    {"name": "pipeline.execute", "description": "Trigger DevOps pipelines"},
    {"name": "pipeline.delete", "description": "Delete DevOps pipelines"},
    {"name": "deployment.create", "description": "Deploy and promote builds"},
    {"name": "deployment.rollback", "description": "Rollback failed deployments"},
    {"name": "release.manage", "description": "Approve and manage release planning"},
    {"name": "monitor.view", "description": "View metrics, traces, and central logs"},
    {"name": "incident.manage", "description": "Acknowledge and resolve system incidents"},
    {"name": "alert.manage", "description": "Configure alert rule parameters"},
    {"name": "dashboard.write", "description": "Configure custom analytics dashboards"},
    {"name": "copilot.chat", "description": "Access AI Copilot chat capabilities"},
    {"name": "knowledge.manage", "description": "Ingest and manage copilot knowledge bases"},
    {"name": "agent.execute", "description": "Run specialized AI agents for code, security, database etc."},
    {"name": "billing.view", "description": "View billing invoices and subscription details"},
    {"name": "billing.manage", "description": "Modify subscription plans and update payment details"},
    {"name": "admin.portal", "description": "Access global platform administration portal"},
]

ROLE_MATRIX = {
    "SuperAdmin": [
        "org:write", "org:billing", "project:write", "project:delete",
        "sprint:write", "repo:write", "repo:read", "ai:review",
        "test:write", "test:execute", "infra:write", "audit:read",
        "test.execute", "test.schedule", "test.cancel", "report.view", "analytics.view",
        "pipeline.create", "pipeline.edit", "pipeline.execute", "pipeline.delete",
        "deployment.create", "deployment.rollback", "release.manage",
        "monitor.view", "incident.manage", "alert.manage", "dashboard.write",
        "copilot.chat", "knowledge.manage", "agent.execute",
        "billing.view", "billing.manage", "admin.portal"
    ],
    "OrgAdmin": [
        "org:write", "org:billing", "project:write", "project:delete",
        "sprint:write", "repo:write", "repo:read", "ai:review",
        "test:write", "test:execute", "infra:write", "audit:read",
        "test.execute", "test.schedule", "test.cancel", "report.view", "analytics.view",
        "pipeline.create", "pipeline.edit", "pipeline.execute", "pipeline.delete",
        "deployment.create", "deployment.rollback", "release.manage",
        "monitor.view", "incident.manage", "alert.manage", "dashboard.write",
        "copilot.chat", "knowledge.manage", "agent.execute",
        "billing.view", "billing.manage", "admin.portal"
    ],
    "ProjectManager": [
        "project:write", "sprint:write", "repo:write", "repo:read",
        "ai:review", "test:write", "test:execute",
        "test.execute", "test.schedule", "test.cancel", "report.view", "analytics.view",
        "pipeline.create", "pipeline.edit", "pipeline.execute", "pipeline.delete",
        "deployment.create", "deployment.rollback", "release.manage",
        "monitor.view", "dashboard.write",
        "copilot.chat", "agent.execute",
        "billing.view"
    ],
    "Developer": [
        "sprint:write", "repo:read", "ai:review", "test:execute",
        "test.execute", "report.view", "analytics.view",
        "pipeline.execute", "deployment.create",
        "monitor.view", "dashboard.write",
        "copilot.chat", "knowledge.manage", "agent.execute",
        "billing.view"
    ],
    "QA Engineer": [
        "repo:read", "test:write", "test:execute",
        "test.execute", "test.schedule", "test.cancel", "report.view", "analytics.view",
        "pipeline.execute",
        "monitor.view",
        "copilot.chat", "agent.execute",
        "billing.view"
    ],
    "DevOps": [
        "repo:read", "test:execute", "infra:write",
        "test.execute", "test.cancel", "report.view", "analytics.view",
        "pipeline.create", "pipeline.edit", "pipeline.execute", "deployment.create", "deployment.rollback",
        "monitor.view", "incident.manage", "alert.manage", "dashboard.write",
        "copilot.chat", "knowledge.manage", "agent.execute",
        "billing.view", "billing.manage"
    ]
}

async def seed_database_defaults(db: AsyncSession) -> None:
    """
    Populates permissions and standard RBAC roles matrix.
    Called on startup and test environment preparations.
    """
    logger.info("Database Seeder: Initializing default permission metrics...")
    
    # 1. Seed Permissions
    permissions_map = {}
    for p_info in DEFAULT_PERMISSIONS:
        q = select(Permission).where(Permission.name == p_info["name"])
        existing = (await db.execute(q)).scalar_one_or_none()
        if not existing:
            perm = Permission(name=p_info["name"], description=p_info["description"])
            db.add(perm)
            await db.flush()
            permissions_map[p_info["name"]] = perm
            logger.info(f"Database Seeder: Created permission {p_info['name']}")
        else:
            permissions_map[p_info["name"]] = existing

    # 2. Seed Default Organization Roles (Using a Nil UUID or base config reference)
    # Organization Specific Roles will be cloned from these defaults during organization creation.
    # For global template mapping, we seed default templates associated with Nil Organization ID.
    nil_org_id = uuid.UUID("00000000-0000-0000-0000-000000000000")
    
    for r_name, p_list in ROLE_MATRIX.items():
        q = select(Role).where(Role.name == r_name, Role.organization_id == nil_org_id)
        existing_role = (await db.execute(q)).scalar_one_or_none()
        
        if not existing_role:
            role = Role(
                name=r_name,
                description=f"System template for default role: {r_name}",
                organization_id=nil_org_id
            )
            # Map permissions according to matrix configuration
            for p_name in p_list:
                perm_obj = permissions_map.get(p_name)
                if perm_obj:
                    role.permissions.append(perm_obj)
            
            db.add(role)
            await db.flush()
    # 3. Seed Default Subscription Plans
    from app.models.billing import SubscriptionPlan
    plans_data = [
        {"name": "Starter", "price": 0.0, "max_seats": 1, "max_tokens": 100000, "max_storage": 5000000000},
        {"name": "Professional", "price": 49.0, "max_seats": 5, "max_tokens": 2000000, "max_storage": 50000000000},
        {"name": "Business", "price": 199.0, "max_seats": 20, "max_tokens": 10000000, "max_storage": 200000000000},
        {"name": "Enterprise", "price": 999.0, "max_seats": 100, "max_tokens": 100000000, "max_storage": 1000000000000}
    ]
    for plan in plans_data:
        q = select(SubscriptionPlan).where(SubscriptionPlan.name == plan["name"])
        existing = (await db.execute(q)).scalar_one_or_none()
        if not existing:
            p = SubscriptionPlan(**plan)
            db.add(p)
            logger.info(f"Database Seeder: Created subscription plan {plan['name']}")

    await db.commit()
    logger.info("Database Seeder: Seeding process completed successfully.")

async def clone_roles_for_organization(db: AsyncSession, organization_id: uuid.UUID) -> None:
    """
    Clones default role configurations and registers permissions association
    for a newly bootstrapped tenant organization.
    """
    nil_org_id = uuid.UUID("00000000-0000-0000-0000-000000000000")
    logger.info(f"Database Seeder: Provisioning organization roles for Tenant ID: {organization_id}")
    
    # Load all template roles
    q = select(Role).where(Role.organization_id == nil_org_id)
    template_roles = (await db.execute(q)).scalars().all()
    
    # Load all default permissions
    qp = select(Permission)
    all_perms = {p.name: p for p in (await db.execute(qp)).scalars().all()}
    
    for template in template_roles:
        new_role = Role(
            name=template.name,
            description=template.description,
            organization_id=organization_id
        )
        # Resolve mapped permissions
        template_perm_names = ROLE_MATRIX.get(template.name, [])
        for name in template_perm_names:
            p_obj = all_perms.get(name)
            if p_obj:
                new_role.permissions.append(p_obj)
        
        db.add(new_role)
        await db.flush()
        
    await db.commit()
    logger.info(f"Database Seeder: Finished cloning roles for Tenant ID: {organization_id}")
