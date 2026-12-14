# AGENTS.md

Instructions for AI coding agents working on this repository.

## Project

AutoCare AI — an intelligent vehicle service management capstone prototype.
FastAPI + SQLModel + LangGraph + Gemini backend, React (Vite) frontend.
Eight iterations, each isolated in its own file/folder (see below).

## Commands

Run everything from the directory shown. Activate the venv first:
`..\..\venv\Scripts\Activate.ps1` (from `autocare-ai\backend`; venv lives at the docs root).

```powershell
# backend (cwd: autocare-ai/backend)
python -m pytest                 # 34 tests, fully offline (no API key needed)
python seed.py                   # demo data + sample manuals (idempotent)
python -m uvicorn app.main:app --port 8000

# frontend (cwd: autocare-ai/frontend)
npm install
npm run dev                      # http://127.0.0.1:5173, proxies /api -> :8000
npm run build                    # production build check
```

Run single modules from `backend` as `python -m app.ai.llm` (no `.py` suffix),
or directly as `python path\to\file.py` — files have a `__main__` bootstrap so
they work from any folder. Never `python -m file.py` (invalid).

## Layout

```
autocare-ai/
├── backend/
│   ├── app/
│   │   ├── main.py              # mounts all 8 iteration routers, /api/health
│   │   ├── core/                # config (.env loader), JWT, RBAC permissions
│   │   ├── database/            # SQLModel session + all entities
│   │   ├── schemas/             # Pydantic models (only file with a non-empty __init__.py)
│   │   ├── ai/                  # llm.py (Gemini), rag/ (chunker, chroma, bm25), agents/ (LangGraph)
│   │   └── iterations/iteration1..8/   # one folder per iteration
│   ├── tests/                   # one test file per iteration
│   ├── data/                    # sample_documents/, uploads/, chroma/ (index), test_chroma/
│   ├── seed.py, rebuild_index.py, requirements.txt, pytest.ini
│   └── autocare.db              # SQLite database
├── frontend/src/
│   ├── App.jsx                  # role-based routes + nav
│   ├── services/api.js          # axios client
│   └── iterations/iteration1..8/Iteration*.jsx   # one page per iteration
└── html/                        # static overview site (in progress)
```

## Conventions

- **One file/folder per iteration.** Backend: `app/iterations/iterationN/iterationN_*.py`.
  Frontend: `src/iterations/iterationN/IterationN*.jsx`. Cross-iteration imports use
  full paths, e.g. `from app.iterations.iteration3.iteration3_rag import retrieve`.
- **Safety first.** `iteration5_safety.run_safety_rules()` is deterministic and runs
  BEFORE any LLM/agent call. LLM output must never override it.
- **Agents propose, backend validates.** LangGraph nodes only produce proposals;
  routes re-check permissions, availability, inventory, and double-booking.
- **Tests are offline.** `tests/conftest.py` sets `GEMINI_API_KEY=""`, `TESTING=true`,
  `DATABASE_URL`, and `CHROMA_DIR` before the app imports. Do not make tests call Gemini.
- **Demo accounts** (after `seed.py`): `customer@demo.com`, `advisor@demo.com`,
  `tech@demo.com`, `inventory@demo.com`, `admin@demo.com` — all `Password123!`.
- All datetimes must be timezone-aware UTC (SQLModel rejects naive values).

## Environment quirks (this machine)

- AppLocker blocks the native extensions in newer wheels of `sqlalchemy` (2.1),
  `mmh3`, `ormsgpack`, `pybase64`, and recent `langgraph-sdk` (needs `meteorjson`).
  `requirements.txt` pins the working versions — do not upgrade them casually.
- Frontend is pinned to Vite 4 (rollup 3, pure JS) for the same reason.
- Vite dev server must bind `127.0.0.1` (IPv6 `::1` localhost issue).
- `.env` with `GEMINI_API_KEY` sits at the docs root (one level above the repo);
  `config.py` finds it automatically. Never commit or copy it into the repo.

## Data locations

- SQLite: `backend/autocare.db`
- Vector index: `backend/data/chroma` — if RAG returns nothing after a crash,
  run `python rebuild_index.py` (re-embeds chunks from SQL; BM25 self-heals).
- Uploads: `backend/data/uploads`; sample manuals: `backend/data/sample_documents`.
