from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from typing import Any, Dict, List, Optional

class BaseAPIException(Exception):
    """Base exception for all system API errors."""
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Optional[List[Dict[str, Any]]] = None
    ):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or []

class NotFoundException(BaseAPIException):
    def __init__(self, message: str = "Requested resource not found", details: Optional[List[Dict[str, Any]]] = None):
        super().__init__(status_code=404, code="RESOURCE_NOT_FOUND", message=message, details=details)

class UnauthenticatedException(BaseAPIException):
    def __init__(self, message: str = "Invalid credentials or missing session", details: Optional[List[Dict[str, Any]]] = None):
        super().__init__(status_code=401, code="UNAUTHENTICATED", message=message, details=details)

class ForbiddenException(BaseAPIException):
    def __init__(self, message: str = "Insufficient permissions to execute action", details: Optional[List[Dict[str, Any]]] = None):
        super().__init__(status_code=403, code="FORBIDDEN", message=message, details=details)

class ValidationException(BaseAPIException):
    def __init__(self, message: str = "Request validation failed", details: Optional[List[Dict[str, Any]]] = None):
        super().__init__(status_code=422, code="VALIDATION_FAILED", message=message, details=details)

class ConflictException(BaseAPIException):
    def __init__(self, message: str = "Resource conflict occurred", details: Optional[List[Dict[str, Any]]] = None):
        super().__init__(status_code=409, code="RESOURCE_CONFLICT", message=message, details=details)

# ----------------------------------------------------
# Exception Handler Registries
# ----------------------------------------------------
def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(BaseAPIException)
    async def base_api_exception_handler(request: Request, exc: BaseAPIException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details
                }
            }
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = []
        for error in exc.errors():
            details.append({
                "field": ".".join([str(p) for p in error.get("loc", [])[1:]]) if len(error.get("loc", [])) > 1 else str(error.get("loc", ["body"])[0]),
                "issue": error.get("msg", "Invalid value"),
                "type": error.get("type", "value_error")
            })
        
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_FAILED",
                    "message": "The request payload did not pass validation checks.",
                    "details": details
                }
            }
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        # Import logger here to prevent circular dependency
        from app.core.logging import logger
        logger.error(f"Unhandled system error: {str(exc)}", exc_info=True)
        
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred on the server.",
                    "details": []
                }
            }
        )
