from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_redoc_html, get_swagger_ui_html

from .api.routes.builds import router as builds_router

def _cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "*").strip()
    if not raw:
        return ["*"]
    return [o.strip() for o in raw.split(",") if o.strip()]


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

# CORS en premier dans la pile (ajouté avant les routes) — requis pour les fronts
# statiques (Surge, etc.). Sur le VPS, rebuild l’image si les en-têtes manquent encore.
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_origin_regex=r"https://.*\.surge\.sh$",
    allow_credentials=False,
    allow_methods=["GET", "HEAD", "OPTIONS"],
    allow_headers=["*"],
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

