# System Architecture Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Draft / Technical Committee Review
* **Date:** July 2, 2026

---

## 1. High-Level Architecture Overview
AI-SEP is structured as a decoupled, microservices-ready Clean Architecture system. The application gateway (FastAPI) handles routing, validation, and core CRUD API operations, while intensive logic (such as repository scanning, test suite execution, and RAG processing) is offloaded to asynchronous worker pools managed by Celery.

### 1.1 Architectural Data Flow
```mermaid
graph TD
    Client[React SPA Frontend] -->|HTTPS/WSS| API_Gateway[FastAPI Gateway]
    
    subgraph Gateway Core
        API_Gateway --> Auth[JWT & RBAC Middleware]
        API_Gateway --> Cache[Redis Cache & Rate Limiter]
        API_Gateway --> Service_Layer[Service Layer - Core Logic]
    end

    subgraph Data Tier
        Service_Layer -->|SQLAlchemy| RDB[(PostgreSQL Relational)]
        Service_Layer -->|Motor Client| DocDB[(MongoDB Logs/Audits)]
        Service_Layer -->|Redis Client| SessionDB[(Redis Caching/KV Store)]
    end

    subgraph Async Processing Queue
        Service_Layer -->|Broker: Redis/RabbitMQ| MessageQueue[RabbitMQ/Redis Message Broker]
        MessageQueue --> ReviewWorker[Celery AI Review Workers]
        MessageQueue --> QAWorker[Celery QA Runner Workers]
    end

    subgraph AI Engine
        ReviewWorker -->|Embedding Query| VectorDB[(FAISS Vector Database)]
        ReviewWorker -->|REST API| Ollama[Local Ollama / OpenAI Provider]
    end
```

---

## 2. Microservice Boundaries

AI-SEP is designed to run as modular service containers. The system decomposes into the following execution contexts:
1. **Frontend App Service**: Serves the static assets (HTML5, JS, CSS) built via Vite/React.
2. **API Gateway & Core Service**: Runs the FastAPI server containing all business operations. Exposes public REST endpoints and manages active WebSocket pipelines.
3. **AI Orchestration Service**: Handles LangChain sequences, local code reviews, embedding generations, and vector DB indexing. It communicates with the core backend via the messaging queues.
4. **Celery Worker Nodes**: Separate deployment clusters designed to scale dynamically depending on queue loads (e.g. `default`, `reviews`, `qa-runners`).

---

## 3. Clean Architecture Design
The backend Python application implements Clean Architecture principles. It enforces a strict separation of concerns, keeping business rules independent of databases, web frameworks, and external dependencies.

### 3.1 Backend Layout Structure & Boundaries
```
backend/app/
  ├── core/               # Enterprise configuration, database connection pools, security rules.
  ├── models/             # Database entity schemas (Pure SQLAlchemy & PyMongo interfaces).
  ├── repositories/       # Repository Pattern. Data-access abstractions. Business logic does not write SQL.
  ├── services/           # Service Layer. Contains raw business logic (e.g. Sprint calculation, AI reviews orchestration).
  ├── api/                # API Routing Layer. FastAPI endpoint routers, inputs validation schemas, CORS settings.
  │     ├── v1/           # Versioned endpoint paths (auth, projects, QA).
  │     └── middlewares/  # Rate limiting, logging context propagation, security policies.
  └── workers/            # Celery task definitions and lifecycle triggers.
```

### 3.2 Key Architecture Patterns
* **Dependency Injection**: Services receive database repositories via constructor parameters. FastAPI uses native `Depends` context providers to inject repository and service dependencies at route boundaries, enabling simple unit testing and mock injection.
* **Repository Pattern**: Repository classes encapsulate queries, database sessions, and data mutations. Services interact with interfaces without knowing if the underlying datastore is PostgreSQL or MongoDB.
* **Event-Driven Database Synchronization**: Critical actions (e.g., repository commits, task transitions) publish event payloads to Celery queues. These processes operate asynchronously to update indexes, run security audits, and generate vector database embeddings without locking user transactions.

---

## 4. AI & RAG Engine Architecture
The AI engine implements a Retrieval-Augmented Generation (RAG) pattern to ensure contextually relevant code generation and analysis:

### 4.1 Knowledge Ingestion Flow
1. Code files, database schemas, and requirement documents are loaded.
2. The documents are split into logical chunks using AST-aware text splitters (preserving function, class, and method contexts).
3. The chunk texts are converted into high-dimensional vectors utilizing local embedding models (e.g., `sentence-transformers`).
4. Vectors are stored in a vectorized search index (**FAISS**).

### 4.2 Semantic Query Flow
When a user asks a question or triggers a review:
1. The user's query is converted to an embedding.
2. A similarity search is performed against the FAISS vector database.
3. The most relevant code snippets and schemas are retrieved.
4. The backend constructs a structured prompt injecting this retrieved context as the "system memory".
5. The prompt is dispatched to the LLM (Ollama or OpenAI compatible API).
6. The generated review/suggestion is returned to the user interface.
