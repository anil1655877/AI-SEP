# Caching Strategy Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Key Key-Value Namespaces & TTL Configurations

To maximize latency reductions and database safety, Redis keys are structured using strict namespaces:

| Namespace / Key Pattern | Data Type | TTL (Time to Live) | Purpose |
| :--- | :--- | :--- | :--- |
| `session:{refresh_token_hash}` | Hash | 7 Days | Session credentials verification, IP origin, and device metadata. |
| `rate_limit:{ip}:{endpoint}` | String | 1 Minute | Rate limit count increments. |
| `project:{project_id}:sprints` | String (JSON) | 30 Minutes | Pre-calculated sprint lists. |
| `rbac:user:{user_id}:permissions` | Set | 5 Minutes | User permissions cache. |
| `analytics:burn_down:{sprint_id}` | String (JSON) | 1 Hour | Aggregated burn-down data points. |
| `lock:review:{pr_id}` | String | 10 Minutes | Distributed lock to prevent double AI reviews on a single PR. |

---

## 2. Caching Implementation Pattern (Cache-Aside)

The core API service implements a **Cache-Aside** (Lazy Loading) pattern for read operations:

```
                       +-----------------------------+
                       | Client Requests Sprint List |
                       +--------------+--------------+
                                      |
                                      v
                        +-------------+-------------+
                        |   Check Redis Cache key   |
                        +-------------+-------------+
                                      |
                       +--------------+--------------+
                       | Cache Hit?                  |
                       +-------+--------------+------+
                               | Yes          | No
                               v              v
            +------------------+----+   +-----+----------------------+
            | Return JSON from Redis|   | Query Postgres Database    |
            +-----------------------+   +-----+----------------------+
                                              |
                                              v
                                        +-----+----------------------+
                                        | Write payload to Redis Cache|
                                        +-----+----------------------+
                                              |
                                              v
                                        +-----+----------------------+
                                        | Return Sprint list payload |
                                        +----------------------------+
```

---

## 3. Distributed Locking (SETNX / Redlock)

To prevent race conditions during automated operations (e.g. two webhook requests triggering testing suites at the same time), the system enforces distributed locking:

### 3.1 Lock Acquisition Algorithm
1. Prior to starting a runner, the service issues:
   ```redis
   SET lock:run:{run_id} "locked" NX PX 300000
   ```
   * `NX`: Only set key if it does not already exist.
   * `PX 300000`: Set auto-expiration at 5 minutes (300,000ms) to prevent stale locks if a worker crashes.
2. If the operation returns `OK`, the lock is acquired, and the background Celery task starts execution.
3. If the operation returns `nil`, the task terminates immediately, avoiding duplicate execution.
4. Upon successful run startup, the worker releases the lock by deleting the key.
