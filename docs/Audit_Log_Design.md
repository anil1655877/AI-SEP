# Audit Log Design Specification
## AI-Native Enterprise Software Engineering Platform (AI-SEP)

### Document Metadata
* **Version:** 1.0.0
* **Author:** Principal Software Architect
* **Status:** Finalized for Phase 2
* **Date:** July 2, 2026

---

## 1. Compliance & Security Goals

Enterprise customers (such as Goldman Sachs, Pfizer, or Salesforce) require a verifiable, tamper-evident audit record of all administrative and write operations.
* **Immutability**: Audit logs are strictly write-once. Update and delete privileges are completely blocked on the MongoDB collection configurations.
* **Compliance Alignment**:
  * **SOC 2 Type II**: Enforces tracking of access permission modifications and SSO credential changes.
  * **GDPR**: Restricts logging of Personal Identifiable Information (PII). User details are logged using the system `user_id` UUID, preventing raw email/name display in log stores.

---

## 2. MongoDB Schema Specification

All audit logs reside in the `audit_logs` collection in MongoDB.

### 2.1 Collection Field Contracts
```json
{
  "$jsonSchema": {
    "bsonType": "object",
    "required": ["timestamp", "organization_id", "user_id", "action", "result", "correlation_id"],
    "properties": {
      "timestamp": {
        "bsonType": "date",
        "description": "UTC timestamp when the event occurred."
      },
      "organization_id": {
        "bsonType": "string",
        "pattern": "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$",
        "description": "Tenant UUID."
      },
      "user_id": {
        "bsonType": "string",
        "pattern": "^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$",
        "description": "User UUID."
      },
      "client_network": {
        "bsonType": "object",
        "required": ["ip", "user_agent"],
        "properties": {
          "ip": { "bsonType": "string" },
          "user_agent": { "bsonType": "string" }
        }
      },
      "action": {
        "bsonType": "string",
        "description": "Categorized action tag, e.g., 'auth.login', 'project.create'."
      },
      "entity": {
        "bsonType": "object",
        "required": ["type", "id"],
        "properties": {
          "type": { "bsonType": "string" },
          "id": { "bsonType": "string" }
        }
      },
      "changes": {
        "bsonType": "object",
        "properties": {
          "before": { "bsonType": "object" },
          "after": { "bsonType": "object" }
        },
        "description": "Comparison diff mapping modified database states."
      },
      "result": {
        "bsonType": "string",
        "enum": ["success", "failed", "denied"]
      },
      "correlation_id": {
        "bsonType": "string",
        "description": "Trace identifier mapping the request path across microservices."
      }
    }
  }
}
```

---

## 3. Database Indexes Configurations

To enable responsive rendering of compliance logs inside the Admin Dashboard, MongoDB utilizes three primary indexes:

1. **Composite Tenant Index**: Mapped to query logs by organization and time bounds.
   ```javascript
   db.audit_logs.createIndex({ organization_id: 1, timestamp: -1 })
   ```
2. **Entity Audit Index**: Evaluates changes done to specific models (e.g., viewing all modifications on project UUID `xyz`).
   ```javascript
   db.audit_logs.createIndex({ "entity.type": 1, "entity.id": 1 })
   ```
3. **Audit Trail Eviction Policy (TTL)**: For non-regulated staging deployments, logs can be auto-evicted after 90 days.
   ```javascript
   db.audit_logs.createIndex({ timestamp: 1 }, { expireAfterSeconds: 7776000 })
   ```
   * *Note*: Production tenants configure active backups to cold storage instead of TTL drops.
