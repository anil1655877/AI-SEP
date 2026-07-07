from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from typing import Any, Dict

def setup_openapi_customization(app: FastAPI) -> None:
    """
    Applies custom titles, descriptions, branding logos, and security schemes
    to the generated OpenAPI JSON payload for Swagger validation.
    """
    def custom_openapi() -> Dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
            
        openapi_schema = get_openapi(
            title="AI-Native Enterprise Software Engineering Platform (AI-SEP)",
            version="1.0.0",
            description=(
                "An AI-powered Software Development Lifecycle (SDLC) platform "
                "orchestrating planning, development, testing, deployment, and logs diagnostics."
            ),
            routes=app.routes,
        )
        
        # Configure JWT Authorization Security Scheme
        openapi_schema["components"] = openapi_schema.get("components", {})
        openapi_schema["components"]["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT",
                "description": "Enter the JWT access token in format: Bearer <token>"
            }
        }
        
        # Enforce global authorization for all endpoints except auth/health routes
        for path in openapi_schema.get("paths", {}).values():
            for method in path.values():
                # Default security to empty list if not explicitly defined
                if "security" not in method:
                    method["security"] = [{"BearerAuth": []}]
                    
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore
