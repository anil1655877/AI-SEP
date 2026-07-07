# Component Diagram Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. System Component Architecture Diagram

The component diagram illustrates the major architectural elements of AI-SEP and their structural interfaces:

```mermaid
graph TB
    subgraph Client Application Layer
        UI_SPA[Vite / React Dashboard SPA]
        Monaco[Monaco Code Editor Panel]
        RTK[Redux Toolkit State Store]
        
        UI_SPA --> Monaco
        UI_SPA --> RTK
    end

    subgraph API Routing & Gateway Layer
        Gateway[FastAPI API Gateway]
        RateLimiter[Redis Rate Limiting Filter]
        AuthMiddleware[JWT / RBAC Middleware]
        
        Gateway --> RateLimiter
        Gateway --> AuthMiddleware
    end

    subgraph Core Business Services Layer
        AuthService[Auth Domain Service]
        ProjectService[Project & Sprint Service]
        RepoSync[VCS Repository Sync Engine]
        QAScheduler[QA Runner Scheduler]
        AIPromptGen[AI Prompt & Review Generator]
    end

    subgraph Messaging & Background Execution
        RabbitMQ[RabbitMQ Event Broker]
        CeleryWorkers[Celery Worker Cluster]
    end

    subgraph Data & Vector Persistence
        SQLAlchemy[SQLAlchemy Postgres Connector]
        MongoDriver[Motor MongoDB Connector]
        RedisDriver[Redis Session Connector]
        FAISSEngine[FAISS Vector Indexes]
    end

    %% Client Interactions
    UI_SPA -->|HTTPS REST / WSS| Gateway

    %% Gateway to Business Services
    AuthMiddleware --> AuthService
    Gateway --> ProjectService
    Gateway --> RepoSync
    Gateway --> QAScheduler
    Gateway --> AIPromptGen

    %% Event Handlers
    RepoSync -->|Publish event| RabbitMQ
    QAScheduler -->|Schedule task| RabbitMQ
    AIPromptGen -->|Request analysis| RabbitMQ
    RabbitMQ --> CeleryWorkers

    %% Database Operations
    AuthService --> SQLAlchemy
    ProjectService --> SQLAlchemy
    RepoSync --> SQLAlchemy
    QAScheduler --> MongoDriver
    CeleryWorkers --> SQLAlchemy
    CeleryWorkers --> MongoDriver
    CeleryWorkers --> FAISSEngine
    RateLimiter --> RedisDriver
