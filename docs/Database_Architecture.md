# Database Architecture Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Polyglot Persistence Strategy

AI-SEP leverages a polyglot persistence model designed to match the data structure, query patterns, and latency requirements of each subsystem:

```
+-----------------------------------------------------------------------------------+
|                                   Core API Layer                                  |
+-----------------------------------------------------------------------------------+
        |                          |                         |              |
        | (SQLAlchemy Asyncpg)     | (Motor / PyMongo)       | (Redis-py)   | (FAISS Engine)
        v                          v                         v              v
+------------------+       +------------------+       +------------+ +-------------+
|    PostgreSQL    |       |     MongoDB      |       |   Redis    | |    FAISS    |
|  Relational DB   |       |   Document DB    |       | Cache & KV | | Vector DB   |
+------------------+       +------------------+       +------------+ +-------------+
| Sprints, Tasks,  |       | Audit logs, Raw  |       | Sessions,  | | Code vector |
| Users, Projects, |       | test outputs,    |       | Rate-limit | | embeddings  |
| API keys, orgs   |       | AI Prompt logs   |       | metadata   | | indices     |
+------------------+       +------------------+       +------------+ +-------------+
```

---

## 2. PostgreSQL Configuration & Connection Pooling

All structured, relational transactional tables reside in PostgreSQL.

### 2.1 Database Connection Parameters
* **Framework integration**: SQLAlchemy async connection pool utilizing the `asyncpg` driver.
* **Pool Size Configurations**:
  * `pool_size`: 20 (base connections per FastAPI worker process).
  * `max_overflow`: 10 (maximum connections allowed above the base limit during request spikes).
  * `pool_timeout`: 30 (seconds to wait for a connection to release before raising a timeout exception).
  * `pool_recycle`: 1800 (seconds after which a connection is closed and recreated to prevent memory leak accumulation).
* **PgBouncer Integration**: In high-load production environments, PgBouncer is deployed in front of PostgreSQL configured in `transaction` pooling mode to support thousands of active client connections.

### 2.2 Replication & High Availability
* **Primary-Replica Setup**: A single writable Primary node with streaming replication to two secondary Read Replicas (placed across different availability zones).
* **Read-Write Splitting**:
  * Write operations (INSERT, UPDATE, DELETE) and transaction blocks are routed directly to the Primary database.
  * Analytical operations and dashboard read requests are routed to the Read Replicas.

---

## 3. Multi-Tenancy Architecture (Row-Level Security)

To ensure enterprise-grade security and isolation, AI-SEP implements a row-level partitioning isolation design:

### 3.1 Organization-Based Isolation
* Every tenant table (e.g. Users, Sprints, Repositories, TestCases) contains an `organization_id` column of type `UUID` referencing the core `organizations` table.
* Database queries are scoped with `WHERE organization_id = :current_org_id` dynamically applied at the repository layer.
* PostgreSQL Row Level Security (RLS) is enabled on all tenant tables:
  ```sql
  ALTER TABLE users ENABLE ROW LEVEL SECURITY;
  
  CREATE POLICY tenant_isolation_policy ON users
    USING (organization_id = current_setting('app.current_organization_id', true)::uuid);
  ```

---

## 4. MongoDB Schema Strategy (Unstructured Storage)

MongoDB stores schema-flexible telemetry logs, test result payloads, and AI conversation histories.

### 4.1 Storage Allocations
* **Audit Logs**: Stored in a capped collection or indexed by timestamp to allow automated TTL eviction of logs older than compliance requirements (e.g., 7 years).
* **Test Telemetry**: Captures raw output JSON records from Playwright, Locust, and OWASP scanners. Avoids relational schema constraints.
* **AI Logs**: Logs prompts, responses, token counts, processing latency, and execution feedback.

### 4.2 Write Concern & Durability
* Audit writes utilize a write concern of `w: "majority"` to guarantee logs are written to a quorum of replica set nodes before returning success, preventing data loss.

---

## 5. Redis Cache & Connection Store

Redis functions as a high-speed caching engine and background job broker.

* **Deployment Configuration**: Redis cluster mode with a minimum of 3 master nodes and 3 replicas for failover.
* **Data Eviction Policy**: Configured with `volatile-lru` (Least Recently Used with an expiration set) to protect critical sessions and queue tasks from unexpected eviction.
