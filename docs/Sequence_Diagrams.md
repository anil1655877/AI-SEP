# Sequence Diagrams Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Authentication & MFA Verification Sequence

This flow illustrates the user signing in, verifying MFA credentials, setting secure JWT tokens, and establishing roles in the request context:

```mermaid
sequenceDiagram
    autonumber
    actor Developer as Client (React SPA)
    participant GW as API Gateway (FastAPI)
    participant Auth as Auth Domain Service
    participant Cache as Redis Cache
    participant DB as PostgreSQL DB

    Developer->>GW: POST /api/v1/auth/login (email, password)
    GW->>Auth: Validate Credentials
    Auth->>DB: Fetch user profile password hash
    DB-->>Auth: Password hash
    Auth->>Auth: Verify password (bcrypt)
    
    alt Password Invalid
        Auth-->>GW: Credentials invalid exception
        GW-->>Developer: HTTP 401 Unauthorized
    else Password Valid
        Auth->>Cache: Save temporary login context
        Auth-->>GW: Credentials approved (MFA required)
        GW-->>Developer: HTTP 200 OK { mfa_required: true, ticket_id: "tmp_uuid" }
    end

    Developer->>GW: POST /api/v1/auth/mfa/verify (ticket_id, code)
    GW->>Auth: Validate MFA TOTP
    Auth->>Cache: Fetch login context by ticket_id
    Cache-->>Auth: User metadata + MFA Secret
    Auth->>Auth: Validate code (PyOTP token assertion)
    
    alt MFA Code Valid
        Auth->>GW: Verification complete (Generate tokens)
        GW->>Developer: Set-Cookie: refresh_token (HttpOnly, Secure)<br>Return payload: access_token (JWT)
    else MFA Code Invalid
        Auth-->>GW: MFA validation failed
        GW-->>Developer: HTTP 400 Bad Request
    end
```

---

## 2. Git Commit Hook Processing & RAG Ingestion

This sequence maps how git commit webhooks trigger background AST scans and update the semantic RAG index:

```mermaid
sequenceDiagram
    autonumber
    actor GitSrv as VCS Provider (GitHub/GitLab)
    participant GW as API Gateway (FastAPI)
    participant Repo as Repository Service
    participant MQ as RabbitMQ Message Broker
    participant Celery as Celery AI Ingestion Worker
    participant FAISS as FAISS Vector DB

    GitSrv->>GW: POST /api/v1/webhooks/git (Signature headers, Event payload)
    GW->>GW: Verify payload cryptographic signature
    GW->>Repo: Forward payload
    Repo->>MQ: Publish event `repo.commit_pushed` { repo_url, commit_sha, file_diffs }
    Repo-->>GitSrv: HTTP 202 Accepted
    
    MQ->>Celery: Deliver job `ingest_repository_to_rag`
    activate Celery
    Celery->>Celery: Fetch changed files code content
    Celery->>Celery: Run AST chunking (identify class & function blocks)
    Celery->>Celery: Convert code blocks to embeddings (Sentence-Transformers)
    Celery->>FAISS: Index vector embeddings mapped to file metadata
    Celery->>MQ: Publish event `ai.index_updated` { repo_id, commit_sha }
    deactivate Celery
```

---

## 3. Asynchronous AI Code Review & Annotation

This flow details how creating a Pull Request triggers the automated AI Review runner:

```mermaid
sequenceDiagram
    autonumber
    actor Engineer as Engineer
    participant VCS as VCS Provider (e.g. GitHub)
    participant GW as API Gateway (FastAPI)
    participant AI as AI Engine Service
    participant MQ as RabbitMQ Message Broker
    participant Worker as Celery AI Review Worker
    participant Ollama as Local Ollama Service

    Engineer->>VCS: Open Pull Request
    VCS->>GW: Webhook trigger: `pull_request.opened`
    GW->>AI: Trigger review pipeline
    AI->>MQ: Publish job `execute_ai_review` { pr_id, diffs }
    AI-->>VCS: HTTP 202 Accepted
    
    MQ->>Worker: Consume `execute_ai_review`
    activate Worker
    Worker->>Worker: Extract files & code line numbers from diffs
    Worker->>Worker: Query FAISS for adjacent code context (RAG)
    Worker->>Ollama: Generate code reviews (prompt + diff + code context)
    Ollama-->>Worker: Recommendations markdown payload
    Worker->>GW: Publish results REST call
    GW->>VCS: POST comments to Pull Request file lines via GitHub API
    deactivate Worker
```
