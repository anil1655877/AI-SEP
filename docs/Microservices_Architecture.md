# Microservices Architecture Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Microservice Responsibilities & Database Ownership

Each service operates within a bounded context, owning its database interactions and communicating via strict REST APIs or asynchronous event flows:

| Service | Core Responsibilities | DB / Tables Owned | Inter-service Comm |
| :--- | :--- | :--- | :--- |
| **API Gateway** | Request routing, Rate limiting, CORS, Global middleware, WebSocket connections aggregation. | None | Routing proxy |
| **Auth Service** | JWT issuance, SSO validation, MFA setups, session tracking. | PostgreSQL: `users`, `roles`, `permissions` | Sync (REST) |
| **Org Service** | Organization metadata management, billing configuration, team rosters. | PostgreSQL: `organizations`, `teams` | Sync (REST) |
| **Project Service** | Project creation, epics, sprints, stories, task allocations. | PostgreSQL: `projects`, `sprints`, `user_stories`, `tasks`, `bugs` | Sync + Async |
| **Repo Service** | Git repository integration, branch indexing, commits webhooks synchronization. | PostgreSQL: `repositories`, `branches`, `commits`, `pull_requests` | Async (RabbitMQ) |
| **AI Engine** | Code reviews, AST structural extraction, RAG index creation, unit test generations. | MongoDB: `ai_conversations`, `ai_prompts`<br>Vector DB: FAISS indices | Async (RabbitMQ) |
| **Testing Service** | Execution orchestration for Playwright, Locust, OWASP. | PostgreSQL: `test_suites`, `test_cases`<br>MongoDB: `test_executions`, `automation_runs` | Async (RabbitMQ) |
| **Reporting Service** | Compiled data export generation (PDF, Docx, Excel). | None (Aggregates via other services) | Sync (REST) |
| **Notification Service**| Real-time alerts via WebSockets, email, Slack integrations. | PostgreSQL: `notifications` | Async (RabbitMQ) |
| **File Service** | Presigned S3 url generations, secure attachments validation. | PostgreSQL: `attachments` | Sync (REST) |

---

## 2. In-Depth Service Contract Specs (Examples)

### 2.1 AI Engine Service
* **Events Subscribed**: `repo.pr_opened`, `repo.commit_pushed`
* **Events Published**: `ai.review_completed`, `ai.bug_predicted`
* **REST Endpoints**:
  * `POST /api/v1/ai/review-diff` (Triggers immediate AST code review)
  * `POST /api/v1/ai/generate-tests` (Generates pytest templates)
* **Background Jobs**:
  * `ingest_repository_to_rag`: Chunks and indexes git code files to FAISS database.
  * `process_pr_review_async`: Deep processing of large pull request diff structures.

### 2.2 Testing Service
* **Events Subscribed**: `pipeline.trigger_qa`
* **Events Published**: `qa.execution_finished`
* **REST Endpoints**:
  * `POST /api/v1/qa/run-suite` (Launches test run execution pipeline)
  * `GET /api/v1/qa/runs/{run_id}/logs` (WebSocket pipe for logs streaming)
* **Background Jobs**:
  * `execute_playwright_scenarios`: Runs browser tests in dedicated headless sidecars.
  * `run_security_dependency_check`: Pulls OWASP vulnerability records to audit packages.

---

## 3. Communication Architecture Pattern

```mermaid
graph TD
    Client[React Frontend] -->|REST / WS| Gateway[API Gateway]
    
    subgraph Synchronous Communication
        Gateway -->|REST| AuthService[Auth Service]
        Gateway -->|REST| OrgService[Org Service]
        Gateway -->|REST| ProjectService[Project Service]
    end
    
    subgraph Asynchronous Event Bus
        ProjectService -->|Publish task.update| EventBus[RabbitMQ Message Broker]
        RepoService -->|Publish repo.commit| EventBus
        
        EventBus -->|Consume| AIEngine[AI Engine Service]
        EventBus -->|Consume| NotificationService[Notification Service]
        EventBus -->|Consume| TestingService[Testing Service]
    end
```
* **Synchronous Calls**: Client requests that require immediate response (like validating MFA, viewing task details, or logging in) are processed via synchronous HTTP REST APIs.
* **Asynchronous Calls**: Long-running operations (such as code reviews, performance scans, and email notifications) publish messages to **RabbitMQ**, enabling isolated queue processors to perform tasks in the background.
