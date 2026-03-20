from __future__ import annotations

from fastapi import FastAPI

from .api.routes.builds import router as builds_router


app = FastAPI(
    title="WoW BIS API",
    version="1.0.0",
    description="API serving Wowhead BIS builds from local JSON dataset.",
)

app.include_router(builds_router)


@app.get("/healthz")
def healthz() -> dict:
    return {"ok": True}

