# Background Jobs Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Queue Architecture & Priorities

To isolate CPU-intensive operations and prevent high-priority transactional notifications from being delayed by slow test execution pipelines, AI-SEP implements dedicated queues in Celery:

| Queue Name | Worker Allocation | Typical Tasks | Max Concurrency / Pod |
| :--- | :--- | :--- | :--- |
| `default` | General Pods | Welcome emails, real-time alert broadcasts, task assignment updates. | 50 (threads) |
| `git-sync` | Disk-Optimized Pods | Repository AST scanning, branch synchronization, commit history parsing. | 4 (processes) |
| `ai-reviews` | GPU-Optimized Pods | Dynamic code diff review, unit test templates creation, prompt engineering sequences. | 2 (processes) |
| `qa-runners` | Playwright-Ready Pods | Playwright UI regressions, Locust load scenarios execution, OWASP checks. | 2 (processes) |

---

## 2. Dynamic Asynchronous Task Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Queued : Task published (RabbitMQ)
    Queued --> Running : Picked up by Celery Worker
    Running --> Success : Task executed without error
    Running --> Failed : Exception raised
    
    Failed --> Retrying : max_retries not exceeded (Exponential backoff)
    Retrying --> Running
    
    Failed --> DLQ : max_retries exceeded
    DLQ --> [*] : Alert SRE / Log failure details
    Success --> [*] : Save results to Redis
```

---

## 3. Task Retry & Error Handling Policies

All workers implement strict execution policies:

### 3.1 Exponential Backoff Rules
To prevent overloading dependency endpoints (such as VCS systems or local LLMs) when exceptions occur, task retry delays scale exponentially:
```python
# Task Retry Example Config
@celery_app.task(
    bind=True,
    max_retries=5,
    default_retry_delay=60,
    autoretry_for=(httpx.HTTPError, ConnectionError),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True
)
def run_ai_diff_review(self, pr_id):
    # Execution logic...
```
* **Backoff Multiplier**: Retries automatically schedule at 60s, 120s, 240s, 480s, and capping at 600s.
* **Jitter**: Introduces random variations of $\pm 10$ seconds to prevent thundering herd scenarios on database backends.

### 3.2 Dead Letter Queue (DLQ) Routing
Tasks that exceed `max_retries` publish their metadata and exception trace logs to a specialized dead-letter queue `aisep.dlq`. This routes to:
1. Recording the trace details in MongoDB `failed_jobs_log`.
2. Emitting a critical system alert via slack/telemetry monitoring.

---

## 4. Scheduled Chronicles (Celery Beat)

The cron engine runs centralized scheduled events:
* **`analytics_cache_prewarm`**: Scheduled at `*/30 * * * *` (every 30 minutes) to pre-aggregate active sprint dashboard metrics in Redis cache.
* **`database_partition_rotation`**: Scheduled at `0 2 * * *` (every day at 2:00 AM) to drop expired partitions and create new tables for transactional logs.
* **`subscription_status_check`**: Scheduled at `0 0 * * 0` (every Sunday at midnight) to audit active corporate seat plans.
