# Entity Relationship (ER) Diagram Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Relational Entity Relationship Diagram

The diagram below represents the core database tables and their relationships in the PostgreSQL relational storage engine. All tables contain audit properties (e.g. `created_at`, `updated_at`, `deleted_at` for soft deletes).

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ USERS : contains
    ORGANIZATIONS ||--o{ TEAMS : contains
    ORGANIZATIONS ||--o{ PROJECTS : owns
    ORGANIZATIONS ||--o{ API_KEYS : issues
    ORGANIZATIONS ||--o{ INTEGRATIONS : configures
    ORGANIZATIONS ||--o{ WEBHOOKS : registers

    TEAMS }o--o{ USERS : members
    PROJECTS ||--o{ EPICS : contains
    PROJECTS ||--o{ REPOSITORIES : connects
    PROJECTS ||--o{ FEATURE_FLAGS : defines
    PROJECTS ||--o{ SECRETS_METADATA : stores
    PROJECTS ||--o{ DEPLOYMENT_PIPELINES : runs
    PROJECTS ||--o{ TEST_SUITES : runs

    REPOSITORIES ||--o{ BRANCHES : has
    REPOSITORIES ||--o{ PULL_REQUESTS : opens
    BRANCHES ||--o{ COMMITS : registers
    PULL_REQUESTS }o--|| BRANCHES : sources
    PULL_REQUESTS }o--|| BRANCHES : targets

    EPICS ||--o{ USER_STORIES : contains
    SPRINTS ||--o{ USER_STORIES : schedules
    PROJECTS ||--o{ SPRINTS : manages

    USER_STORIES ||--o{ TASKS : includes
    USER_STORIES ||--o{ BUGS : includes
    
    USERS ||--o{ TASKS : assigned_to
    USERS ||--o{ BUGS : assigned_to
    
    TASKS ||--o{ COMMENTS : has
    TASKS ||--o{ ATTACHMENTS : includes
    BUGS ||--o{ COMMENTS : has

    TEST_SUITES ||--o{ TEST_CASES : defines
    TEST_CASES ||--o{ TEST_EXECUTIONS : records
    AUTOMATION_RUNS ||--o{ TEST_EXECUTIONS : drives

    USERS ||--o{ AI_CONVERSATIONS : starts
    AI_CONVERSATIONS ||--o{ AI_PROMPTS : contains
    AI_PROMPTS ||--|| AI_RESPONSES : generates
    
    DEPLOYMENT_PIPELINES ||--o{ BUILD_JOBS : runs
    DEPLOYMENT_PIPELINES ||--o{ RELEASE_VERSIONS : tags
    DEPLOYMENT_PIPELINES ||--o{ INFRASTRUCTURE_RESOURCES : provisions
    DEPLOYMENT_PIPELINES ||--o{ INCIDENT_REPORTS : reports
```

---

## 2. Table-level Key Schemas

### 2.1 Core Identity Relations
* **ORGANIZATIONS**: The primary tenant model.
* **USERS**: Relational shadow user table mapped to identities.
* **TEAMS**: Junction groups for user allocations.
* **ROLES & PERMISSIONS**: Dynamic RBAC matrix bindings.

### 2.2 Board & Task Relations
* **PROJECTS**: Container for sprints, stories, epics, and configurations.
* **SPRINTS**: Tracks sprint timelines, velocity indices, and statuses.
* **EPICS & USER_STORIES**: Traditional agile metadata models.
* **TASKS & BUGS**: Core operational units. Features recursive parent bindings (for sub-tasks).

### 2.3 Version Control System Relations
* **REPOSITORIES**: Represents connected git accounts.
* **BRANCHES & COMMITS**: Sync models for AST parsing and code analysis.
* **PULL_REQUESTS**: Integration entity for automated code reviews.

### 2.4 Test & Automation Relations
* **TEST_SUITES**: Groupings of automated/manual tests.
* **TEST_CASES**: Core assertions, requirements, steps, and expected results.
* **TEST_EXECUTIONS**: Individual outputs of automated or manual verification actions.
* **AUTOMATION_RUNS**: Batch executor wrappers tracking execution reports.
