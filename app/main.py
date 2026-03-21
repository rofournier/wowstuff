from __future__ import annotations

from fastapi import FastAPI
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html

from .api.routes.builds import router as builds_router


app = FastAPI(
    title="WoW BIS API",
    version="1.0.0",
    description="Wowhead BIS builds API (SQLite): classes, specs, roles, variants, items.",
    # Schéma servi en interne sur /openapi.json ; Nginx (location /bis-api/)
    # réécrit /bis-api/openapi.json → /openapi.json.
    openapi_url="/openapi.json",
    # On désactive les pages auto : root_path ne force pas l’URL du schéma dans
    # Swagger UI, le navigateur charge alors /openapi.json (404 derrière Nginx).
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

