# Velocore AI — Intelligent Vehicle Service Management

Capstone prototype: **FastAPI + LangGraph + Gemini + ChromaDB** backend with a
**React (Vite)** frontend, organised so that each of the eight roadmap
iterations lives in its own file.

> Prototype with synthetic data only. AI suggestions never replace a qualified
> mechanic's inspection. Not a certified diagnostic tool.

## Project layout

```text
autocare-ai/
├── backend/
│   ├── app/
│   │   ├── main.py                     # mounts all 8 iteration routers
│   │   ├── core/                       # config (.env loader), JWT security, RBAC
│   │   ├── database/                   # SQLModel session + all entities
│   │   ├── schemas/                    # Pydantic request/response models
│   │   ├── ai/
│   │   │   ├── llm.py                  # Gemini chat + embeddings (offline fallback)
│   │   │   ├── rag/                    # chunker, ChromaDB store, BM25 index
│   │   │   └── agents/                 # typed LangGraph state + graph (7 agents)
│   │   └── iterations/                 # ← one folder per iteration
│   │       ├── iteration1/iteration1_foundation.py    # auth, JWT, RBAC, role layouts
│   │       ├── iteration2/iteration2_vehicles.py      # vehicles, guided intake, statuses
│   │       ├── iteration3/iteration3_rag.py           # upload → embed → Chroma → cited answers
│   │       ├── iteration4/iteration4_hybrid_rag.py    # BM25 + vector + RRF + filters + rerank
│   │       ├── iteration5/iteration5_safety.py        # deterministic red-flag rules + escalations
│   │       ├── iteration6/iteration6_agents.py        # LangGraph workflow → structured proposal
│   │       ├── iteration7/iteration7_booking.py       # availability, confirm, parts, approvals
│   │       └── iteration8/iteration8_analytics.py     # dashboard, narrative, evaluations
│   ├── tests/                          # pytest: one file per iteration (34 tests)
│   ├── data/sample_documents/          # synthetic manuals used by the demo
│   ├── seed.py                         # demo users, vehicles, parts, schedule
│   └── requirements.txt
└── frontend/
    └── src/
        ├── App.jsx                     # role-based customer/staff navigation
        ├── services/api.js             # axios client + auth token handling
        └── iterations/                 # ← one folder per iteration
            ├── iteration1/Iteration1Auth.jsx
            ├── iteration2/Iteration2Vehicles.jsx
            ├── iteration3/Iteration3Assistant.jsx
            ├── iteration4/Iteration4Hybrid.jsx
            ├── iteration5/Iteration5Safety.jsx
            ├── iteration6/Iteration6Agents.jsx
            ├── iteration7/Iteration7Booking.jsx
            └── iteration8/Iteration8Dashboard.jsx
```

## Prerequisites

- Python 3.11+ (verified on 3.13) with the packages in `backend/requirements.txt`
- Node.js 18+ (verified on 24)
- A Gemini API key in `.env` at the repository root:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-key-here
LLM_MODEL=gemini-2.0-flash
```

> **Note for this machine:** an Application Control (AppLocker) policy blocks
> `pip.exe` and the native extensions shipped in *newer* wheels of a few
> packages (`sqlalchemy` 2.1, `mmh3`, `ormsgpack`, `pybase64`, and the
> `meteorjson` pulled in by recent `langgraph-sdk`). `requirements.txt` pins
> the versions that work around this, so both the provided `venv/` and a
> freshly created venv run the app. Alternatively, install with
> `python -m pip install --user -r backend/requirements.txt` into system
> Python (also verified).

## Run

### 1. Backend

```bash
cd autocare-ai/backend
python -m pip install -r requirements.txt   # or --user for system Python
python seed.py                 # synthetic demo data + sample manuals
python -m uvicorn app.main:app --port 8000
```

API docs: http://127.0.0.1:8000/docs

### 2. Frontend

```bash
cd autocare-ai/frontend
npm install
npm run dev                    # http://127.0.0.1:5173 (proxies /api → :8000)
```

### 3. Tests

```bash
cd autocare-ai/backend
python -m pytest               # 34 tests, offline (no API key needed)
```

## Demo accounts (after `python seed.py`)

| Role | Email | Password |
|---|---|---|
| Customer | customer@demo.com | Password123! |
| Advisor | advisor@demo.com | Password123! |
| Technician | tech@demo.com | Password123! |
| Inventory | inventory@demo.com | Password123! |
| Admin | admin@demo.com | Password123! |

## The eight iterations

| # | File (backend) | Deliverable |
|---|---|---|
| 1 | `iteration1_foundation.py` | Role-specific application access (auth + RBAC) |
| 2 | `iteration2_vehicles.py` | Register a vehicle, submit a service request |
| 3 | `iteration3_rag.py` | Document-grounded assistant with citations |
| 4 | `iteration4_hybrid_rag.py` | Hybrid retrieval for exact terms + natural language |
| 5 | `iteration5_safety.py` | Configured high-risk requests are escalated |
| 6 | `iteration6_agents.py` | Structured service proposal from 7 agents |
| 7 | `iteration7_booking.py` | Validated booking / inventory business actions |
| 8 | `iteration8_analytics.py` | Dashboard, narrative summaries, evaluation runs |

## Safety & privacy

- Deterministic safety rules run **before** any LLM/agent workflow and can
  never be overridden by model output.
- Rules are prototype examples and must be reviewed by qualified automotive
  professionals before any real-world use.
- Use synthetic data in demos; never commit `.env` or real customer data.
