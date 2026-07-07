import contextvars
import json
import logging
import sys
from datetime import datetime
from typing import Any, Dict

# Context variables for distributed tracing context propagation
correlation_id_ctx = contextvars.ContextVar("correlation_id", default="-")
user_id_ctx = contextvars.ContextVar("user_id", default="-")

class StructuredJsonFormatter(logging.Formatter):
    """
    Custom formatter that outputs log entries as single-line JSON structures,
    injecting current correlation ID and User Context variables.
    """
    def format(self, record: logging.LogRecord) -> str:
        log_payload: Dict[str, Any] = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "filename": record.filename,
            "line_number": record.lineno,
            "correlation_id": correlation_id_ctx.get(),
            "user_id": user_id_ctx.get()
        }

        # Include exception trace context if available
        if record.exc_info:
            log_payload["exception"] = self.formatException(record.exc_info)

        # Include extra attributes explicitly passed in log calls
        if hasattr(record, "extra") and isinstance(record.extra, dict):
            for k, v in record.extra.items():
                if k not in log_payload:
                    log_payload[k] = v

        return json.dumps(log_payload)

def setup_structured_logging(log_level: str = "INFO") -> None:
    """
    Initializes root logger, registering the JSON structured formatter to stdout.
    """
    root_logger = logging.getLogger()
    
    # Remove existing handlers to prevent duplicate print statements
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    formatter = StructuredJsonFormatter()
    handler.setFormatter(formatter)
    
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    
    # Suppress verbose dependency logs
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)

# Run initial logging bootstrap
setup_structured_logging()
logger = logging.getLogger("aisep-core")
