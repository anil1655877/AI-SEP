# Event Flow Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. RabbitMQ Topology & Message Routing

AI-SEP uses **RabbitMQ** as the primary message broker. Dynamic message routing is managed using Topic Exchanges, enabling multiple backend services to consume the same event streams independently.

```
                  +--------------------------------+
                  |  Exchange: aisep.events (Topic)|
                  +---------------+----------------+
                                  |
         +------------------------+--------------------------+
         | Routing Key:           | Routing Key:             | Routing Key:
         | repo.commit_pushed     | pipeline.trigger_qa      | notification.*
         v                        v                          v
+------------------+     +------------------+       +------------------+
| Queue:           |     | Queue:           |       | Queue:           |
| ai.ingest        |     | qa.execution     |       | notifications    |
+------------------+     +------------------+       +------------------+
| Worker:          |     | Worker:          |       | Worker:          |
| Celery AI Ingest |     | Celery QA Runner |       | WS Broadcaster   |
+------------------+     +------------------+       +------------------+
```

---

## 2. Event Message Contracts (JSON Schema Definitions)

### 2.1 Event: `repo.commit_pushed`
Published by the Repository Service when a new commit webhook is received.
* **Routing Key**: `repo.commit_pushed`
* **Payload Structure**:
  ```json
  {
    "event_id": "2d9c1b7e-613d-4c3e-bdc9-20dbb730ca12",
    "timestamp": "2026-07-02T14:12:06Z",
    "organization_id": "d0f8c3a7-5421-4d1a-be38-511cf23ab9f1",
    "repository": {
      "id": "e4b2d1c9-7603-4f9e-b9b5-680de83b927a",
      "url": "https://github.com/enterprise/ai-core"
    },
    "commit": {
      "sha": "8f8b8c2d3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b",
      "branch": "main",
      "message": "feat: add secure auth validation middleware",
      "author": {
        "name": "Jane Developer",
        "email": "jane@enterprise.com"
      }
    }
  }
  ```

### 2.2 Event: `pipeline.trigger_qa`
Published by the Project or CI/CD Service when a build pipeline step triggers testing validation.
* **Routing Key**: `pipeline.trigger_qa`
* **Payload Structure**:
  ```json
  {
    "event_id": "4a7b2d1c-901d-403d-bc8e-1082c730cb41",
    "timestamp": "2026-07-02T14:12:07Z",
    "automation_run_id": "3c9d2e7a-bf2d-4dd6-ac9d-51a8dcb9287a",
    "project_id": "e4b2d1c9-7603-4f9e-b9b5-680de83b927a",
    "test_suite_id": "9d1b7e4c-3a2d-419b-a3d8-51cf23ab9f12",
    "environment": {
      "type": "staging",
      "variables": {
        "BASE_URL": "https://staging.ai-core.enterprise.com"
      }
    }
  }
  ```

### 2.3 Event: `ai.review_completed`
Published by the AI Engine Service upon completion of pull request review.
* **Routing Key**: `ai.review_completed`
* **Payload Structure**:
  ```json
  {
    "event_id": "6c7d2e7b-f2df-4ad6-ac8d-12ab2c730cb1",
    "timestamp": "2026-07-02T14:12:08Z",
    "pr_id": "b9f5e4b2-c12f-45a7-9bdd-20dbb730ca42",
    "status": "success",
    "review": {
      "score": 85,
      "findings": [
        {
          "file": "app/core/security.py",
          "line": 42,
          "severity": "high",
          "type": "security_vulnerability",
          "comment": "Insecure key derivation. Utilize PBKDF2 or bcrypt instead of SHA-256 directly."
        }
      ]
    }
  }
  ```
