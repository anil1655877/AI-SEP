# Security Model Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Authentication & Token Handshake

AI-SEP uses a dual-token JWT architecture to secure all client transactions:

### 1.1 Access Token Structure (JWT)
* **Algorithm**: HMAC-SHA256 (`HS256`) or asymmetric `RS256` (recommended for distributed microservices).
* **Expiry**: 15 minutes.
* **Payload Claims**:
  ```json
  {
    "sub": "user_uuid_12345",
    "email": "jane@enterprise.com",
    "org_id": "org_uuid_67890",
    "role": "Developer",
    "permissions": ["project:read", "repo:write"],
    "exp": 1782916800,
    "iss": "aisep-auth-service"
  }
  ```

### 1.2 Refresh Token Structure
* **Storage**: Cryptographically secure, random 64-byte string.
* **Security Constraints**: Stored exclusively in the client's browser as a cookie with attributes `HttpOnly`, `Secure`, `SameSite=Strict`, and a `/api/v1/auth/refresh` path boundary. Mapped in Redis to prevent replay attacks.

---

## 2. SSO/OAuth 2.0 Integration Flow

```mermaid
sequenceDiagram
    autonumber
    actor Dev as Developer (React UI)
    participant GW as API Gateway
    participant SSO as Identity Provider (Okta/Keycloak)
    participant Auth as Auth Domain Service

    Dev->>GW: Click "Login with SSO"
    GW-->>Dev: Redirect to Identity Provider OAuth URL
    Dev->>SSO: Authenticate & Approve permissions
    SSO-->>Dev: Redirect to /callback?code=AUTH_CODE
    Dev->>GW: POST /api/v1/auth/sso/callback { code }
    GW->>Auth: Validate OAuth Authorization Code
    Auth->>SSO: POST /oauth/token (code + Client Credentials)
    SSO-->>Auth: ID Token (JWT) + Access Token
    Auth->>Auth: Parse claims & map to local database user profile
    Auth-->>GW: Issue AI-SEP JWT Access/Refresh tokens
    GW-->>Dev: Set-Cookie: refresh_token<br>Return access_token
```

---

## 3. Data Protection & Secrets Encryption

To secure sensitive keys (such as connected Git integration OAuth tokens or deployment credentials), the platform implements symmetric cryptography:

### 3.1 Encryption Key Envelope (AWS KMS)
* Client repository credentials are encrypted using **Fernet (AES-128 in CBC mode)**.
* Encryption key lifecycle: The symmetric key is encrypted using AWS Key Management Service (KMS) or Google Cloud KMS, and resolved in application memory during container startup. Plain-text key keys are never written to disk or logs.

---

## 4. Input Validation & OWASP Mitigations
* **Pydantic Schemas**: All incoming API payloads are parsed and validated by strict Pydantic rules to prevent parameter injection.
* **XSS Sanitization**: Input fields containing HTML structures (e.g. comment threads, requirements descriptions) are stripped of scripts and script tags utilizing bleach/demjson libraries before being saved.
* **CSRF Protection**: Access tokens are transmitted via the `Authorization` header instead of local storage, neutralizing standard cross-site request forgery vectors.
