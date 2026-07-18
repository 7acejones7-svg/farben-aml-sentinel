from __future__ import annotations

import json
import os
import time
import uuid

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.config import STATIC_DIR
from app.data_seed.seed import ensure_seeded
from app.public_site import ROUTE_TO_PAGE, render_page, router as public_router

app = FastAPI(
    title="Farben AML Sentinel API",
    description="Offline deterministic multi-agent AML demonstration platform for Farben Information.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    response.headers["x-process-time-ms"] = f"{(time.perf_counter() - started) * 1000:.2f}"
    response.headers["x-content-type-options"] = "nosniff"
    response.headers["x-frame-options"] = "DENY"
    response.headers["referrer-policy"] = "strict-origin-when-cross-origin"
    response.headers["permissions-policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith(("/api", "/console")):
        response.headers["x-robots-tag"] = "noindex, nofollow"
    return response


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    details = json.loads(json.dumps(exc.errors(), default=str))
    return JSONResponse(status_code=422, content={"error": {"code": "validation_error", "message_key": "errors.validation_error", "details": details, "request_id": request.headers.get("x-request-id")}})


@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error": {"code": "internal_error", "message_key": "errors.internal_error", "details": [], "request_id": request.headers.get("x-request-id")}})


app.include_router(router, prefix="/api")
app.include_router(public_router)
app.mount("/assets", StaticFiles(directory=STATIC_DIR), name="assets")


@app.get("/", include_in_schema=False)
def public_home(request: Request):
    return render_page(request, "home", "en")


@app.get("/zh", include_in_schema=False)
def public_home_zh(request: Request):
    return render_page(request, "home", "zh")


def _register_public_pages() -> None:
    def make_handler(page_name: str, locale: str):
        def handler(request: Request):
            return render_page(request, page_name, locale)

        return handler

    for path, page in ROUTE_TO_PAGE.items():
        if not path:
            continue
        app.add_api_route(f"/{path}", make_handler(page, "en"), methods=["GET"], include_in_schema=False, name=f"public_{page}_en")
        app.add_api_route(f"/zh/{path}", make_handler(page, "zh"), methods=["GET"], include_in_schema=False, name=f"public_{page}_zh")


_register_public_pages()


@app.get("/console", include_in_schema=False)
def console():
    return FileResponse(STATIC_DIR / "index.html", headers={"X-Robots-Tag": "noindex, nofollow"})


@app.get("/{path:path}", include_in_schema=False)
def spa_fallback(path: str):
    return HTMLResponse(
        "<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'><meta name='robots' content='noindex'><title>Page not found | Farben AML</title><link rel='stylesheet' href='/assets/public.css'></head><body><main class='shell demo-notice'><span>404</span><div><h1>Page not found</h1><p>The page you requested is not available.</p><a class='button' href='/'>Return to Farben AML</a></div></main></body></html>",
        status_code=404,
    )


ensure_seeded()


if __name__ == "__main__":
    uvicorn.run("main:app", host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8000")), reload=False)
