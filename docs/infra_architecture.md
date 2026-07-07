# Infrastructure Architecture & Setup Guide
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Infrastructure Architect
* **Status:** Finalized for Phase 3
* **Date:** July 2, 2026

---

## 1. Container Security & Guidelines
All containers in the AI-SEP platform adhere to standard enterprise compliance:
1. **Non-Root Execution**: Every Dockerfile switches to a custom user ID (e.g. `aisep:10001` or `nginx:101`) to prevent host-privilege execution vulnerabilities.
2. **Multi-Stage Builds**: Development utilities (build-essential, npm devDependencies) are discarded in final runners, maintaining image sizes below 150MB for core microservices.
3. **Dedicated Health Checks**: Real-time health signals are declared using native commands (`curl`, `wget`, or `celery inspect ping`) to allow early detection of deadlocks.

---

## 2. Environment Variables & Configurations

Applications are configured through standard environments, avoiding hardcoded dependencies:

### 2.1 Database & Connectors Settings
* `DATABASE_URL`: SQLAlchemy connection string (`postgresql+asyncpg://[user]:[password]@[host]:[port]/[db]`).
* `MONGO_URL`: Telemetry connection string (`mongodb://[host]:[port]/[db]`).
* `REDIS_URL`: Cache and connection pool parameters (`redis://[host]:[port]/[db]`).

### 2.2 Global Parameters
* `ENVIRONMENT`: Deployment mode (`development`, `testing`, `production`).
* `LOG_LEVEL`: Log filtration limits (`DEBUG`, `INFO`, `WARNING`, `ERROR`).
* `JWT_SECRET`: Crypto signature key for credentials validation.

---

## 3. Developer Local Setup Guide

Follow these instructions to start the development environment locally:

### 3.1 Prerequisites
* Install Docker Desktop (v24.0.0+) or Docker Engine.
* For GPU acceleration support on local reviews, ensure NVIDIA Container Toolkit is configured.

### 3.2 Running the Stack
1. Clone the project and navigate to the root directory.
2. Initialize local environment parameters.
3. Run the development docker-compose:
   ```bash
   docker compose -f infrastructure/compose/docker-compose.dev.yml up -d --build
   ```
4. Verify all container health statuses:
   ```bash
   docker compose -f infrastructure/compose/docker-compose.dev.yml ps
   ```
5. The API gateway Swagger documentation is available at `http://localhost:8000/docs`, and the frontend interface launches on `http://localhost:5173`.
