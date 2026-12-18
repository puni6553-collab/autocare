"""Velocore AI — FastAPI application entrypoint.

Mounts all eight iteration routers (each iteration lives in its own file
under app/iterations/).
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

if __package__ in (None, ""):  # direct run: python main.py (any cwd)
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings
from app.database.session import init_db
from app.iterations.iteration1 import iteration1_foundation
from app.iterations.iteration2 import iteration2_vehicles
from app.iterations.iteration3 import iteration3_rag
from app.iterations.iteration4 import iteration4_hybrid_rag
from app.iterations.iteration5 import iteration5_safety
from app.iterations.iteration6 import iteration6_agents
from app.iterations.iteration7 import iteration7_booking
from app.iterations.iteration8 import iteration8_analytics

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
INDEX_HTML = FRONTEND_DIST / "index.html"


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Velocore AI",
    description="Intelligent Vehicle Service Management — capstone prototype",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (
    iteration1_foundation,
    iteration2_vehicles,
    iteration3_rag,
    iteration4_hybrid_rag,
    iteration5_safety,
    iteration6_agents,
    iteration7_booking,
    iteration8_analytics,
):
    app.include_router(module.router)


@app.get("/")
def root():
    if INDEX_HTML.is_file():
        return FileResponse(INDEX_HTML)
    return RedirectResponse(url="/docs")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_configured": bool(settings.GEMINI_API_KEY),
        "llm_model": settings.LLM_MODEL,
    }


if INDEX_HTML.is_file():
    _assets = FRONTEND_DIST / "assets"
    if _assets.is_dir():
        app.mount("/assets", StaticFiles(directory=_assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        if (
            full_path
            and candidate.is_file()
            and candidate.is_relative_to(FRONTEND_DIST.resolve())
        ):
            return FileResponse(candidate)
        return FileResponse(INDEX_HTML)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
