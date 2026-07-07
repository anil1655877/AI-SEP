import time
import uuid
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logging import logger, correlation_id_ctx, user_id_ctx
from app.core.redis import redis_manager
from app.core.exceptions import BaseAPIException

class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """
    Middleware that intercepts incoming requests, extracts or generates
    a unique Correlation ID, and binds it to contextvars for structured logs logging.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        corr_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
        
        # Set context variable
        token = correlation_id_ctx.set(corr_id)
        
        try:
            response: Response = await call_next(request)
            response.headers["X-Correlation-ID"] = corr_id
            return response
        finally:
            # Clean up context
            correlation_id_ctx.reset(token)

class RequestTimingMiddleware(BaseHTTPMiddleware):
    """
    Logs execution duration for all incoming requests.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.perf_counter()
        
        response = await call_next(request)
        
        process_time = time.perf_counter() - start_time
        logger.info(
            f"Request completed: {request.method} {request.url.path} - HTTP {response.status_code} in {process_time:.4f}s",
            extra={"extra": {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_sec": process_time
            }}
        )
        return response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Injects standard OWASP compliance headers into responses.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline';"
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Enforces IP-based rate limiting using Redis buckets.
    """
    async def dispatch(self, request: Request, call_next) -> Response:
        # Bypass rate limits on health check routes
        if request.url.path in ("/health", "/readiness", "/liveness", "/metrics"):
            return await call_next(request)
            
        client_ip = request.client.host if request.client else "unknown_ip"
        rate_limit_key = f"rate_limit:{client_ip}:{request.url.path}"
        
        try:
            # Limit to 100 requests per minute per endpoint
            hit_count = await redis_manager.increment_rate_limit(rate_limit_key, window_seconds=60)
            if hit_count > 100:
                logger.warning(f"Rate limit exceeded for IP: {client_ip} on path: {request.url.path}")
                # We return standard JSON response directly
                from fastapi.responses import JSONResponse
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "TOO_MANY_REQUESTS",
                            "message": "Rate limit exceeded. Try again in a minute.",
                            "details": []
                        }
                    }
                )
        except Exception as e:
            # Fallback gracefully if Redis is offline during platform bootstrap
            logger.error(f"Redis rate limiter exception: {str(e)}")

        return await call_next(request)

def register_platform_middlewares(app: FastAPI) -> None:
    """Registers core operational middlewares in correct order of execution."""
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(RequestTimingMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
