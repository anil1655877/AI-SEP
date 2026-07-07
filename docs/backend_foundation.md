# Backend Foundation Specification & Guide
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 4
* **Date:** July 2, 2026

---

## 1. Clean Architecture Code Flow

AI-SEP follows a strict **Clean Architecture** pattern to separate logic:

```
+-------------------------------------------------------------------------------+
|                       API Routing Layer (FastAPI Routers)                     |
+---------------------------------------+---------------------------------------+
                                        | (Dependency Injection: Depends)
                                        v
+-------------------------------------------------------------------------------+
|                     Service Layer (Business Logic Validation)                 |
+---------------------------------------+---------------------------------------+
                                        | (Repository Layer Call)
                                        v
+-------------------------------------------------------------------------------+
|                     Repository Layer (Database Query Execution)               |
+---------------------------------------+---------------------------------------+
                                        | (SQLAlchemy AsyncSession)
                                        v
+-------------------------------------------------------------------------------+
|                        Data Access Tier (PostgreSQL/MongoDB)                  |
+-------------------------------------------------------------------------------+
```

1. **API Router**: Validates payloads via Pydantic schemas, logs correlation IDs, and forwards requests to target services.
2. **Service Layer**: Applies business logic validation rules (e.g. confirming user holds permissions on the project) and coordinates database actions.
3. **Repository Layer**: Abstraicts database interactions (PostgreSQL DMLs or MongoDB collection commands).

---

## 2. Directory Layout & Coding Standards

### 2.1 Backend App Folder Structures
```
backend/app/
  ├── core/               # Configuration settings, middlewares, logger, exception mapping
  ├── models/             # SQLAlchemy declarative entities
  ├── repositories/       # Abstraction of SQL database transactions
  ├── services/           # Business logic orchestration
  ├── schemas/            # Pydantic data schemas (input/output)
  └── main.py             # FastAPI entrypoint, metrics configurations, liveness routes
```

### 2.2 Core Coding Guidelines
* **Type Hints**: All function parameters, return variables, and class fields must define strict Python type annotations.
* **Asynchronous Execution**: Database operations, caching queries, and audit logs are managed using `async`/`await` patterns.
* **Pydantic Validation**: Do not parse raw JSON payloads inside controllers. Direct inputs through specialized Pydantic request models.

---

## 3. Configuration variables Reference

| Variable Name | Default Value | Description |
| :--- | :--- | :--- |
| `DATABASE_URL` | `postgresql+asyncpg://...` | Async connection URL for PostgreSQL. |
| `MONGO_URL` | `mongodb://...` | Connection URL for MongoDB. |
| `REDIS_URL` | `redis://...` | Cache and task broker queue URL. |
| `JWT_SECRET_KEY` | `super_secret_...` | Hash seed key for JWT access generation. |
| `LOG_LEVEL` | `INFO` | Level threshold for JSON formatted logging. |
