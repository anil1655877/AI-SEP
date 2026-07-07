# Data Dictionary Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Global Field Standards

All PostgreSQL tables must implement the following audit columns to ensure consistent lineage tracking:
* `id`: `UUID PRIMARY KEY DEFAULT gen_random_uuid()`
* `created_at`: `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
* `updated_at`: `TIMESTAMPTZ NOT NULL DEFAULT NOW()`
* `deleted_at`: `TIMESTAMPTZ NULL` (Used for soft deletes. Checked by default filters: `WHERE deleted_at IS NULL`)
* `created_by`: `UUID NULL` (References `users.id`)
* `updated_by`: `UUID NULL` (References `users.id`)

---

## 2. Core Relational Tables (PostgreSQL)

### 2.1 organizations
Defines the enterprise tenant account.
* Columns:
  * `id`: `UUID` (PK)
  * `name`: `VARCHAR(255) UNIQUE NOT NULL`
  * `domain`: `VARCHAR(255) UNIQUE NOT NULL` (e.g. `microsoft.com`)
  * `status`: `VARCHAR(50) NOT NULL DEFAULT 'active'`
  * `settings`: `JSONB NOT NULL DEFAULT '{}'` (customization parameters)

### 2.2 users
Internal system credentials and attributes.
* Columns:
  * `id`: `UUID` (PK)
  * `organization_id`: `UUID` (FK -> `organizations.id`, NOT NULL)
  * `email`: `VARCHAR(255) UNIQUE NOT NULL`
  * `password_hash`: `VARCHAR(255) NOT NULL`
  * `first_name`: `VARCHAR(100) NOT NULL`
  * `last_name`: `VARCHAR(100) NOT NULL`
  * `is_active`: `BOOLEAN NOT NULL DEFAULT TRUE`
  * `mfa_secret`: `VARCHAR(255) NULL`
  * `mfa_enabled`: `BOOLEAN NOT NULL DEFAULT FALSE`

### 2.3 teams
Junction group logic.
* Columns:
  * `id`: `UUID` (PK)
  * `organization_id`: `UUID` (FK, NOT NULL)
  * `name`: `VARCHAR(100) NOT NULL`
  * `description`: `TEXT NULL`

### 2.4 user_teams
Many-to-many lookup for user-team mapping.
* Columns:
  * `user_id`: `UUID` (FK -> `users.id`, PK, NOT NULL)
  * `team_id`: `UUID` (FK -> `teams.id`, PK, NOT NULL)

### 2.5 roles
RBAC custom roles.
* Columns:
  * `id`: `UUID` (PK)
  * `organization_id`: `UUID` (FK, NOT NULL)
  * `name`: `VARCHAR(100) NOT NULL`
  * `description`: `VARCHAR(255) NULL`

### 2.6 permissions
Pre-configured operational nodes.
* Columns:
  * `id`: `UUID` (PK)
  * `name`: `VARCHAR(100) UNIQUE NOT NULL` (e.g., `project:write`, `test:execute`)
  * `description`: `VARCHAR(255) NULL`

### 2.7 role_permissions
Mapping permissions to roles.
* Columns:
  * `role_id`: `UUID` (FK -> `roles.id`, PK, NOT NULL)
  * `permission_id`: `UUID` (FK -> `permissions.id`, PK, NOT NULL)

### 2.8 user_roles
Mapping roles to users.
* Columns:
  * `user_id`: `UUID` (FK -> `users.id`, PK, NOT NULL)
  * `role_id`: `UUID` (FK -> `roles.id`, PK, NOT NULL)

---

## 3. Product Management (Agile Boards)

### 3.1 projects
* Columns:
  * `id`: `UUID` (PK)
  * `organization_id`: `UUID` (FK, NOT NULL)
  * `name`: `VARCHAR(255) NOT NULL`
  * `key`: `VARCHAR(50) NOT NULL` (e.g., `AISEP`)
  * `description`: `TEXT NULL`

### 3.2 epics
* Columns:
  * `id`: `UUID` (PK)
  * `project_id`: `UUID` (FK -> `projects.id`, NOT NULL)
  * `title`: `VARCHAR(255) NOT NULL`
  * `description`: `TEXT NULL`

### 3.3 sprints
* Columns:
  * `id`: `UUID` (PK)
  * `project_id`: `UUID` (FK, NOT NULL)
  * `name`: `VARCHAR(255) NOT NULL`
  * `start_date`: `TIMESTAMPTZ NOT NULL`
  * `end_date`: `TIMESTAMPTZ NOT NULL`
  * `status`: `VARCHAR(50) NOT NULL DEFAULT 'planned'` (planned, active, completed)

### 3.4 user_stories
* Columns:
  * `id`: `UUID` (PK)
  * `epic_id`: `UUID` (FK -> `epics.id`, NULL)
  * `sprint_id`: `UUID` (FK -> `sprints.id`, NULL)
  * `project_id`: `UUID` (FK, NOT NULL)
  * `title`: `VARCHAR(255) NOT NULL`
  * `description`: `TEXT NULL`
  * `points`: `INTEGER NOT NULL DEFAULT 0`
  * `priority`: `VARCHAR(50) NOT NULL DEFAULT 'medium'` (low, medium, high, critical)
  * `status`: `VARCHAR(50) NOT NULL DEFAULT 'todo'` (todo, in_progress, QA, done)

### 3.5 tasks
* Columns:
  * `id`: `UUID` (PK)
  * `user_story_id`: `UUID` (FK -> `user_stories.id`, NOT NULL)
  * `assigned_to`: `UUID` (FK -> `users.id`, NULL)
  * `title`: `VARCHAR(255) NOT NULL`
  * `description`: `TEXT NULL`
  * `status`: `VARCHAR(50) NOT NULL DEFAULT 'todo'`
  * `parent_task_id`: `UUID` (FK -> `tasks.id`, NULL) (for sub-tasks support)

### 3.6 bugs
* Columns:
  * `id`: `UUID` (PK)
  * `user_story_id`: `UUID` (FK -> `user_stories.id`, NULL)
  * `project_id`: `UUID` (FK, NOT NULL)
  * `title`: `VARCHAR(255) NOT NULL`
  * `description`: `TEXT NULL`
  * `status`: `VARCHAR(50) NOT NULL DEFAULT 'open'`
  * `severity`: `VARCHAR(50) NOT NULL DEFAULT 'medium'` (low, medium, major, blocker)
  * `assigned_to`: `UUID` (FK -> `users.id`, NULL)

---

## 4. Version Control Integration

### 4.1 repositories
* Columns:
  * `id`: `UUID` (PK)
  * `project_id`: `UUID` (FK, NOT NULL)
  * `name`: `VARCHAR(255) NOT NULL`
  * `url`: `VARCHAR(512) NOT NULL`
  * `provider`: `VARCHAR(50) NOT NULL` (github, gitlab)
  * `access_token`: `VARCHAR(512) NULL` (encrypted token)

### 4.2 branches
* Columns:
  * `id`: `UUID` (PK)
  * `repository_id`: `UUID` (FK -> `repositories.id`, NOT NULL)
  * `name`: `VARCHAR(255) NOT NULL`

### 4.3 commits
* Columns:
  * `id`: `UUID` (PK)
  * `branch_id`: `UUID` (FK -> `branches.id`, NOT NULL)
  * `sha`: `VARCHAR(100) NOT NULL`
  * `message`: `TEXT NOT NULL`
  * `author_name`: `VARCHAR(255) NOT NULL`
  * `author_email`: `VARCHAR(255) NOT NULL`

### 4.4 pull_requests
* Columns:
  * `id`: `UUID` (PK)
  * `repository_id`: `UUID` (FK, NOT NULL)
  * `title`: `VARCHAR(255) NOT NULL`
  * `source_branch_id`: `UUID` (FK -> `branches.id`, NOT NULL)
  * `target_branch_id`: `UUID` (FK -> `branches.id`, NOT NULL)
  * `status`: `VARCHAR(50) NOT NULL DEFAULT 'open'` (open, merged, closed)

---

## 5. QA & Automation Testing

### 5.1 test_suites
* Columns:
  * `id`: `UUID` (PK)
  * `project_id`: `UUID` (FK, NOT NULL)
  * `name`: `VARCHAR(255) NOT NULL`
  * `description`: `TEXT NULL`

### 5.2 test_cases
* Columns:
  * `id`: `UUID` (PK)
  * `test_suite_id`: `UUID` (FK -> `test_suites.id`, NOT NULL)
  * `title`: `VARCHAR(255) NOT NULL`
  * `steps`: `TEXT NOT NULL`
  * `expected_result`: `TEXT NOT NULL`
  * `type`: `VARCHAR(50) NOT NULL` (api, ui, security, accessibility, database)

### 5.3 automation_runs
* Columns:
  * `id`: `UUID` (PK)
  * `project_id`: `UUID` (FK, NOT NULL)
  * `triggered_by`: `UUID` (FK -> `users.id`, NOT NULL)
  * `status`: `VARCHAR(50) NOT NULL DEFAULT 'pending'` (pending, running, passed, failed)

### 5.4 test_executions
* Columns:
  * `id`: `UUID` (PK)
  * `test_case_id`: `UUID` (FK -> `test_cases.id`, NOT NULL)
  * `automation_run_id`: `UUID` (FK -> `automation_runs.id`, NULL)
  * `status`: `VARCHAR(50) NOT NULL` (passed, failed, skipped)
  * `executed_by`: `UUID` (FK -> `users.id`, NULL)
  * `execution_time_ms`: `INTEGER NOT NULL DEFAULT 0`
  * `error_log`: `TEXT NULL`

---

## 6. Document & Logs (MongoDB Collections)

MongoDB documents include standard `_id` (ObjectId) and `created_at` timestamps.

### 6.1 audit_logs
Immutable records.
* Fields:
  * `organization_id`: `String` (UUID)
  * `user_id`: `String` (UUID)
  * `action`: `String` (e.g., `user.login`, `sprint.complete`)
  * `client_ip`: `String`
  * `payload`: `Document` (JSON payload detailing changes)

### 6.2 activity_logs
Operational actions shown on board activity feeds.
* Fields:
  * `project_id`: `String` (UUID)
  * `user_id`: `String` (UUID)
  * `action`: `String`
  * `message`: `String`

### 6.3 ai_conversations
* Fields:
  * `user_id`: `String` (UUID)
  * `title`: `String`
  * `model_name`: `String`

### 6.4 ai_prompts & ai_responses
* Fields:
  * `conversation_id`: `ObjectId`
  * `prompt_text`: `String`
  * `response_text`: `String`
  * `tokens_used`: `Int32`
  * `latency_ms`: `Int32`
