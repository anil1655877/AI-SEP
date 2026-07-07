# File Storage Design Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Storage Topology & S3 Directory Hierarchy

All binary file storage (user avatars, sprint report attachments, QA test artifacts, logs exports) is offloaded to an AWS S3 (or compatible MinIO/GCS) bucket.

Files are stored using a structured object prefix hierarchy to enforce tenant boundaries:

```
s3://aisep-enterprise-storage/
  ├── uploads/
  │     └── org_{organization_uuid}/
  │           ├── avatars/
  │           │     └── user_{user_uuid}.png
  │           └── project_{project_uuid}/
  │                 └── attachments/
  │                       └── {attachment_uuid}_{original_filename}.pdf
  └── exports/
        └── org_{organization_uuid}/
              └── reports/
                    └── sprint_{sprint_uuid}_{timestamp}.xlsx
```

---

## 2. Direct-to-S3 Pre-signed Upload Pattern

To protect the core API Gateway from network bottlenecks during large file transfers (e.g. video attachments of UI bugs), files are uploaded directly from client browsers to AWS S3 using secure presigned URLs.

```mermaid
sequenceDiagram
    autonumber
    actor Client as Client (React UI)
    participant GW as API Gateway (FastAPI)
    participant S3 as AWS S3 Storage

    Client->>GW: POST /api/v1/attachments/presign-upload { filename, mime_type, size_bytes }
    GW->>GW: Validate request parameters (e.g., file size < 10MB)
    GW->>GW: Check user authorization scopes
    GW-->>Client: HTTP 200 OK { upload_url: "https://s3...", file_key: "uploads/org_123/..." }
    
    Client->>S3: PUT [upload_url] (Binary file payload)
    S3-->>Client: HTTP 200 OK (Upload confirmed)
    
    Client->>GW: POST /api/v1/attachments/confirm-upload { file_key, original_name, sha256_hash }
    GW->>GW: Validate object exists in S3 (S3 HeadObject query)
    GW->>GW: Insert metadata record into `attachments` table
    GW-->>Client: HTTP 201 Created { attachment_id: "uuid" }
```

---

## 3. Metadata Schema (`attachments` Table)

Database records for stored files reside in PostgreSQL to manage associations and enforce constraints:

* **Table**: `attachments`
* **Columns**:
  * `id`: `UUID` (PK)
  * `organization_id`: `UUID` (FK -> `organizations.id`, NOT NULL)
  * `project_id`: `UUID` (FK -> `projects.id`, NOT NULL)
  * `s3_key`: `VARCHAR(512) NOT NULL` (Storage key)
  * `original_name`: `VARCHAR(255) NOT NULL`
  * `mime_type`: `VARCHAR(100) NOT NULL`
  * `size_bytes`: `BIGINT NOT NULL`
  * `sha256`: `VARCHAR(64) NOT NULL` (File checksum used to detect duplicate uploads)
  * `task_id`: `UUID` (FK -> `tasks.id`, NULL)
  * `bug_id`: `UUID` (FK -> `bugs.id`, NULL)

---

## 4. Storage Security Policies

* **GET Presigned Expiries**: File attachments are never public. To read a file, the client requests a GET pre-signed URL which expires after **15 minutes**.
* **Upload Restrictions**:
  * Maximum file size limit: **10 MB**.
  * File extension whitelist: Image formats (`.png`, `.jpg`, `.gif`), documents (`.pdf`, `.docx`, `.xlsx`, `.txt`), and logs (`.log`, `.json`).
* **Anti-Malware Scans**: A background Celery worker consumes `file.uploaded` notifications and triggers a Docker ClamAV daemon scan on the target S3 object. If malware is detected, the object is immediately deleted, and a security alert is triggered.
