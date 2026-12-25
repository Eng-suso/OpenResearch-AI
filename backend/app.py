import logging
from time import perf_counter

from fastapi import FastAPI, Request
from starlette.responses import Response

from backend.session_api import router

logger = logging.getLogger("uvicorn.error")
app = FastAPI(title="OpenResearch AI")
app.include_router(router)


@app.middleware("http")
async def log_api_request(request: Request, call_next) -> Response:
    started = perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        route = request.scope.get("route")
        logger.error("API %s %s -> 500", request.method, getattr(route, "path", "unmatched"))
        raise
    route = request.scope.get("route")
    logger.info(
        "API %s %s -> %s (%.1f ms)",
        request.method, getattr(route, "path", "unmatched"), response.status_code,
        (perf_counter() - started) * 1000,
    )
    return response


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
