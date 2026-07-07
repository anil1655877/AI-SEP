# Database Normalization Report
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Approved
* **Date:** July 2, 2026

---

## 1. Relational Schema Normalization Goals
To ensure operational efficiency and eliminate update/deletion anomalies under enterprise concurrent loads, the PostgreSQL relational database design strictly implements **Boyce-Codd Normal Form (BCNF)** and **Third Normal Form (3NF)** rules.

### 1.1 Third Normal Form (3NF) Criteria
1. The table is in 2NF (all non-key attributes are fully functionally dependent on the primary key).
2. No transitive dependencies exist (non-key columns do not depend on other non-key columns).

### 1.2 Boyce-Codd Normal Form (BCNF) Criteria
1. For every non-trivial functional dependency $X \rightarrow Y$, the determinant $X$ must be a superkey.

---

## 2. Normalization Analysis & Proofs

Let us examine the structural normalization of three core relational tables:

### 2.1 Table: `users`
* **Attributes**: `id`, `organization_id`, `email`, `password_hash`, `first_name`, `last_name`, `is_active`
* **Functional Dependencies**:
  * $id \rightarrow \{organization\_id, email, password\_hash, first\_name, last\_name, is\_active\}$
  * $email \rightarrow \{id, organization\_id, password\_hash, first\_name, last\_name, is\_active\}$
* **BCNF Proof**: The candidate keys are `id` and `email`. In all functional dependencies, the determinant is a candidate key. Therefore, the table is in BCNF and contains no update anomalies.

### 2.2 Table: `user_teams` (Junction Table)
* **Attributes**: `user_id`, `team_id`
* **Functional Dependencies**: Only the trivial dependency exists:
  * $\{user\_id, team\_id\} \rightarrow \{user\_id, team\_id\}$
* **BCNF Proof**: The candidate key is the composite key $\{user\_id, team\_id\}$. Since the only determinant is the candidate key, the table is in BCNF.

### 2.3 Table: `tasks`
* **Attributes**: `id`, `user_story_id`, `assigned_to`, `title`, `description`, `status`, `parent_task_id`
* **Functional Dependencies**:
  * $id \rightarrow \{user\_story\_id, assigned\_to, title, description, status, parent\_task\_id\}$
* **3NF/BCNF Proof**: The candidate key is `id`. All non-key attributes are functionally determined by the primary key `id`. There are no transitive dependencies (for example, `assigned_to` does not determine `status`, and `user_story_id` does not determine the `title` of the task). Thus, the table is in 3NF and BCNF.

---

## 3. Deliberate Denormalization & Read Optimization

While relational purity is maintained for transactional safety, pure BCNF can slow down real-time dashboards that aggregate metric summaries across hundreds of thousands of records. To resolve this, AI-SEP implements deliberate, structured denormalization:

### 3.1 Caching Aggregates in Redis
* **The Problem**: Rendering the team's sprint velocity require counting completed task points across sprints, which involves joining `sprints`, `user_stories`, and `tasks`.
* **The Solution**: Avoid live SQL joins on every page refresh. The system computes metrics asynchronously and caches the resulting JSON payloads in Redis (key: `analytics:sprint_velocity:<sprint_id>`) with a TTL of 1 hour.
* **Cache Eviction**: Celery tasks capture `task.update` events and trigger cache eviction queries, ensuring updates propagate to the analytics layer within 10 seconds.

### 3.2 MongoDB Telemetry Duplication
* **The Problem**: Test execution logs must show the name of the user who triggered the run. Joining PostgreSQL `users` to MongoDB logs is costly.
* **The Solution**: The user's name and email are duplicated inside the MongoDB `automation_runs` collection at runtime. Because employee profile names change very rarely, this duplication presents a negligible risk of stale data.
