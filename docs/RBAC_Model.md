# Role-Based Access Control (RBAC) Model
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Role-Permission Matrix

The following matrix maps default enterprise roles to fine-grained permission tags. 

* **Permission Legend**:
  * `Y` = Allowed
  * `N` = Denied

| Permission | SuperAdmin | OrgAdmin | ProjectManager | Developer | QA Engineer | DevOps |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **org:write** (Modify Organization) | Y | Y | N | N | N | N |
| **org:billing** (Modify Billing settings) | Y | Y | N | N | N | N |
| **project:write** (Create/Edit projects)| Y | Y | Y | N | N | N |
| **project:delete** (Delete projects) | Y | Y | N | N | N | N |
| **sprint:write** (Manage sprints/backlog) | Y | Y | Y | Y | N | N |
| **repo:write** (Connect git repos) | Y | Y | Y | N | N | N |
| **repo:read** (View codebase file tree) | Y | Y | Y | Y | Y | Y |
| **ai:review** (Trigger code reviews) | Y | Y | Y | Y | N | N |
| **test:write** (Write test cases) | Y | Y | Y | N | Y | N |
| **test:execute** (Trigger test runs) | Y | Y | Y | Y | Y | Y |
| **infra:write** (Deploy applications) | Y | Y | N | N | N | Y |
| **audit:read** (View organization audits)| Y | Y | N | N | N | N |

---

## 2. Contextual RBAC Verification

In addition to static roles, the platform implements **Contextual Scope Checks**. A user might hold the role of `ProjectManager` in Project A, but have only `Developer` permissions in Project B.

### 2.2 Middleware Validation Flow
1. The client sends a request: `POST /api/v1/projects/{project_id}/sprints`.
2. The FastAPI **RBAC Middleware** intercepts the request.
3. The middleware decodes the JWT access token to retrieve the `user_id`.
4. It queries the relational tables mapping `user_id` $\rightarrow$ `role` $\rightarrow$ `project_id`.
5. It validates whether the user's role in the *requested* `project_id` context maps to the `sprint:write` permission.
6. If yes, the request is forwarded to the controller. If not, it blocks immediately with an HTTP 403 Forbidden payload.
7. To minimize database latency, this relationship matrix is cached in Redis (key: `rbac:user:<user_id>:project:<project_id>`) for 5 minutes.
