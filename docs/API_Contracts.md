# API Contracts Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Approved
* **Date:** July 2, 2026

---

## 1. REST API Standards
* **Base URL**: `https://api.ai-sep.enterprise.com`
* **Response Headers**:
  * `Content-Type: application/json`
  * `X-Correlation-ID`: Generated UUID mapping requests through microservices.
* **Global Error Schema**:
  ```json
  {
    "error": {
      "code": "VALIDATION_FAILED",
      "message": "The request payload did not pass validation checks.",
      "details": [
        {
          "field": "email",
          "issue": "Invalid email address format."
        }
      ]
    }
  }
  ```

---

## 2. Endpoint Contracts

### 2.1 POST `/api/v1/auth/login`
Initial authentication login gateway.
* **Request Headers**:
  * `Content-Type: application/json`
* **Request Body**:
  ```json
  {
    "email": "user@enterprise.com",
    "password": "SecurePassword123!"
  }
  ```
* **Responses**:
  * **200 OK**: Credentials validated, MFA verification required.
    ```json
    {
      "mfa_required": true,
      "ticket_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d"
    }
    ```
  * **401 Unauthorized**: Invalid credentials.

### 2.2 POST `/api/v1/auth/mfa/verify`
Finalizes JWT validation via MFA token verification.
* **Request Body**:
  ```json
  {
    "ticket_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "code": "123456"
  }
  ```
* **Responses**:
  * **200 OK**: MFA validated successfully. Sets HTTPOnly cookies: `refresh_token`.
    ```json
    {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "Bearer",
      "expires_in": 900
    }
    ```
  * **400 Bad Request**: Invalid verification code.

### 2.3 POST `/api/v1/projects`
Creates a new project context.
* **Request Headers**:
  * `Authorization: Bearer <jwt_access_token>`
* **Request Body**:
  ```json
  {
    "name": "AI Platform Engine",
    "key": "AIE",
    "description": "Enterprise machine learning orchestrator module"
  }
  ```
* **Responses**:
  * **201 Created**:
    ```json
    {
      "id": "e4b2d1c9-7603-4f9e-b9b5-680de83b927a",
      "organization_id": "d0f8c3a7-5421-4d1a-be38-511cf23ab9f1",
      "name": "AI Platform Engine",
      "key": "AIE",
      "description": "Enterprise machine learning orchestrator module",
      "created_at": "2026-07-02T14:11:39Z"
    }
    ```
  * **403 Forbidden**: Insufficient privileges.

### 2.4 POST `/api/v1/repositories/{repo_id}/review`
Manually queues an AST-informed AI pull request code review.
* **Request Headers**:
  * `Authorization: Bearer <jwt_access_token>`
* **Request Parameters**:
  * `repo_id` (UUID): Target repository identifier.
* **Request Body**:
  ```json
  {
    "pull_request_number": 42,
    "options": {
      "security_only": false,
      "style_check": true
    }
  }
  ```
* **Responses**:
  * **202 Accepted**: Job queued.
    ```json
    {
      "task_id": "6c3a3b7d-fa04-4bed-bf2d-2092c730cb12",
      "status": "queued",
      "message": "AI code review has been scheduled in the queue."
    }
    ```

---

## 3. WebSockets Interface Specifications

### 3.1 Endpoint `/ws/v1/telemetry`
Establishment URL: `wss://api.ai-sep.enterprise.com/ws/v1/telemetry`

#### 3.1.1 Client Connection Handshake
On connection, client must immediately send authorization frame:
```json
{
  "event": "auth",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
  }
}
```

#### 3.1.2 Server Real-time Log Stream Frame
Sent by backend workers when executing a Locust load run or Pytest suite:
```json
{
  "event": "qa_log",
  "data": {
    "automation_run_id": "4b5d2e7a-c3df-4bb6-bc3d-51a8dcb9287a",
    "timestamp": "2026-07-02T14:11:40.123Z",
    "stream": "stdout",
    "content": "Locust executing load step: 500 concurrent users."
  }
}
```
