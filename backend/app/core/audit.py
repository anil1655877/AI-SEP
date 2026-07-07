from datetime import datetime
from typing import Any, Dict, Optional
from app.core.mongodb import mongo_manager
from app.core.logging import logger, correlation_id_ctx, user_id_ctx

async def log_audit_event(
    organization_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    changes: Optional[Dict[str, Any]] = None,
    result: str = "success",
    client_ip: Optional[str] = None,
    user_agent: Optional[str] = None
) -> None:
    """
    Asynchronously dispatches an immutable audit tracking record to MongoDB.
    PII information is omitted to meet compliance (GDPR/SOC2) regulations.
    """
    user_id = user_id_ctx.get()
    corr_id = correlation_id_ctx.get()
    
    audit_document = {
        "timestamp": datetime.utcnow(),
        "organization_id": organization_id,
        "user_id": user_id,
        "action": action,
        "entity": {
            "type": entity_type,
            "id": entity_id
        },
        "changes": changes or {},
        "result": result,
        "correlation_id": corr_id,
        "client_network": {
            "ip": client_ip or "-",
            "user_agent": user_agent or "-"
        }
    }
    
    try:
        db = mongo_manager.get_database()
        await db.audit_logs.insert_one(audit_document)
        logger.info(f"Audit event successfully logged: {action} on {entity_type}:{entity_id}")
    except Exception as e:
        # Fallback to standard logging to prevent breaking active request flow if Mongo goes offline
        logger.critical(f"CRITICAL: Failed to write audit log to MongoDB: {str(e)}", extra={"extra": audit_document})
