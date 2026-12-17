import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
DOCS_DIR = PROJECT_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
CHROMA_DIR = Path(os.getenv("CHROMA_DIR", str(DATA_DIR / "chroma")))

for candidate in (BACKEND_DIR / ".env", PROJECT_DIR / ".env", DOCS_DIR / ".env"):
    if candidate.exists():
        load_dotenv(candidate)
        break
else:
    load_dotenv()


def _bool(name: str, default: str = "false") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    APP_NAME = "Velocore AI"
    DATA_DIR = DATA_DIR
    UPLOADS_DIR = UPLOADS_DIR
    CHROMA_DIR = CHROMA_DIR
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "dev-secret-change-me-0123456789abcdef0123456789abcdef",
    )
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))

    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.0-flash")
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")

    DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BACKEND_DIR / 'autocare.db'}")
    TESTING = _bool("TESTING")
    TOP_K = int(os.getenv("TOP_K", "5"))
    HYBRID_TOP_K = int(os.getenv("HYBRID_TOP_K", "8"))
    RRF_K = int(os.getenv("RRF_K", "60"))
    MIN_RELEVANCE_SCORE = float(os.getenv("MIN_RELEVANCE_SCORE", "0.25"))
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "900"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))

    CORS_ORIGINS = [
        o.strip()
        for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if o.strip()
    ]


settings = Settings()

for path in (DATA_DIR, UPLOADS_DIR, CHROMA_DIR):
    path.mkdir(parents=True, exist_ok=True)