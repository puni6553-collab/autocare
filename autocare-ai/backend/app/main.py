"""Velocore AI — FastAPI application entrypoint.

Mounts all eight iteration routers (each iteration lives in its own file
under app/iterations/).
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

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


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
