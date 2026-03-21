from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html

from .api.routes.builds import router as builds_router


app = FastAPI(
    title="WoW BIS API",
    version="1.0.0",
    description="API serving Wowhead BIS builds from local JSON dataset.",
    # Préfixe public (Nginx strip) : Swagger « Try it out » doit appeler
    # /bis-api/api/v1/... et non /api/v1/... (sinon 404 côté Rails).
    servers=[{"url": "/bis-api", "description": "Public URL prefix (reverse proxy)"}],
    # Schéma en interne sur /openapi.json ; Nginx : /bis-api/openapi.json → /openapi.json.
    openapi_url="/openapi.json",
    docs_url=None,
    redoc_url=None,
)

app.include_router(builds_router)


@app.get("/docs", include_in_schema=False)
def swagger_ui_html() -> object:
    # URL **publique** du schéma (celle vue par le navigateur).
    return get_swagger_ui_html(
        openapi_url="/bis-api/openapi.json",
        title=f"{app.title} - Swagger UI",
    )


@app.get("/redoc", include_in_schema=False)
def redoc_html() -> object:
    return get_redoc_html(
        openapi_url="/bis-api/openapi.json",
        title=f"{app.title} - ReDoc",
    )


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}

