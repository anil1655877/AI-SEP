# Technology Decisions Log (ADR)
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

This document contains the Architecture Decision Records (ADRs) for the core technologies chosen for the development of AI-SEP.

---

## 1. Backend Web Framework: FastAPI (Python)

### 1.1 Context
We require a highly scalable backend API service capable of serving REST endpoints, maintaining persistent WebSocket pipelines, handling high-throughput database operations, and orchestrating machine learning components.

### 1.2 Alternatives Considered
* **Go (Golang)**: Extremely fast, great concurrency, but lacks mature libraries for AI orchestration (like LangChain) and Python-centric data science tools.
* **Node.js (Express/NestJS)**: High network I/O, but single-threaded CPU execution creates bottlenecks for heavy computational workloads (AST parsing, encryption, data exports).

### 1.3 Decision & Rationale
We chose **FastAPI** (Python 3.11+).
* **Asynchronous Execution**: Fully supports `async/await` paradigms, enabling high concurrency on network operations (database queries, external API calls).
* **Type Safety & Validation**: Integrates natively with `Pydantic` v2, performing fast data serialization, deserialization, and strict input validation.
* **Auto-generated Docs**: Automatically produces Swagger/OpenAPI specifications, simplifying API contract management and QA verification.
* **AI/ML Ecosystem**: Python is the standard for AI toolchains. Utilizing FastAPI allows seamless integration with LangChain, FAISS, and tokenization libraries without process boundary boundaries.

---

## 2. Frontend Framework & Tooling: React, TypeScript, Vite & RTK

### 2.1 Context
We need a responsive, highly dynamic, single-page application (SPA) dashboard featuring real-time terminal output, interactive Kanban boards, Monaco code editor instances, and dynamic graphing controls.

### 2.2 Decision & Rationale
* **Vite**: Provides instant hot module replacement (HMR) and fast build packaging compared to legacy Webpack.
* **React + TypeScript**: Enhances development velocity, guarantees type safety across state layers, and makes refactoring reliable.
* **Redux Toolkit (RTK) & RTK Query**: Manages complex global state (user sessions, settings, theme controls) and auto-generates caching/polling hooks for API data retrieval.
* **Tailwind CSS & Material UI (MUI)**: Tailwind is utilized for custom grid designs, micro-animations, and glassmorphism styling, while MUI provides robust, WCAG-compliant interactive elements (menus, dialogs, sliders).

---

## 3. Database Layer: PostgreSQL, MongoDB, and Redis

### 3.1 Context
The application manages highly structured relational entities (Users, Orgs, Tasks, Sprints), high-volume unstructured log structures (Audit logs, raw play results, telemetry), and fast key-value states (caching, sessions, rate limits).

### 3.2 Decision & Rationale
We chose a **Polyglot Persistence** architecture:
1. **PostgreSQL**: Stores relational transactional records. Guarantees ACID compliance, foreign key integrity, and allows complex analytical reporting queries across user activity.
2. **MongoDB**: Stores audit records, test run telemetry, and AI prompt logs. The dynamic document schema accommodates varying test result shapes (e.g., standard pytest output vs. security scans) without schema migrations.
3. **Redis**: Used for high-speed sessions caching, WebSocket connection routing, and rate limiter buckets. It also serves as the results backend and temporary message broker for Celery tasks.

---

## 4. Asynchronous Task Broker & Execution: Celery & Redis

### 4.1 Context
Operations like executing QA suites, importing whole Git branches, running vulnerability audits, and generating AI reviews are slow and cannot block the API gateway HTTP thread.

### 4.2 Decision & Rationale
We chose **Celery** with **Redis** as the broker.
* **Queue Isolation**: Allows tasks to be routed to specific worker groups (e.g., assigning a heavy Playwright script to UI-runner nodes, and quick notifications to default runners).
* **Reliability**: Supports task retries with exponential backoffs, task progress tracking, and remote status checks.

---

## 5. RAG Engine Vector Database: FAISS

### 5.1 Context
For search and AI-review tasks, we need to convert code files into embeddings and query them semantically.

### 5.2 Alternatives Considered
* **PgVector (PostgreSQL extension)**: Excellent, but introduces operational overhead on the primary database for indexing tasks.
* **Qdrant / Milvus**: Enterprise vector databases. Highly performant, but add complexity and operational costs for initial and self-hosted environments.

### 5.3 Decision & Rationale
We chose **FAISS (Facebook AI Similarity Search)**.
* **Local Speed**: Executes lightning-fast semantic queries in-memory.
* **Portability**: Allows saving the vector index directly to disk or loading it dynamically per repository/tenant context, which matches the resource isolation requirements of individual enterprise projects.
