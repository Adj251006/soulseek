"""SoulSeek API server.

    python backend/main.py
    # or: uvicorn app.main:app --reload   (from inside backend/)

Serves the JSON API under /api and, if the frontend has been built, the
compiled React app from frontend/dist - so `python backend/main.py` alone gives
you the whole product on http://127.0.0.1:8000.
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import FastAPI, Request  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from app.api import api_router  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import database_exists, init_db  # noqa: E402
from app.services.feature_store import load_feature_store  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("soulseek")

FRONTEND_DIST = settings.project_root / "frontend" / "dist"

app = FastAPI(
    title="SoulSeek API",
    description="AI-based mood-aware Hindi music recommendation system",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    settings.ensure_dirs()
    if not database_exists():
        log.warning("No database found - creating an empty one. "
                    "Run `python scripts/run_pipeline.py --offline` to populate it.")
        init_db()
    store = load_feature_store(force=True)
    if store.size == 0:
        log.warning("Catalogue is empty. Run: python scripts/run_pipeline.py --offline")
    else:
        log.info("SoulSeek ready - %s", store.stats)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception) -> JSONResponse:
    """Never leak a stack trace to the UI."""
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Something went wrong on our side. Please try again.",
                 "path": request.url.path},
    )


app.include_router(api_router)

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "name": "SoulSeek API",
            "docs": "/docs",
            "note": "Frontend not built yet. Run `npm install && npm run dev` in frontend/, "
                    "or `npm run build` to serve it from here.",
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=False,
                app_dir=str(BACKEND_DIR))
