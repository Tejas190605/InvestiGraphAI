# InvestiGraph AI — Graph-Based Investigation & Evidence Workbench

InvestiGraph AI correlates multi-source investigation records (Call Detail Records, financial transfers, IP logs, and device logins) into canonical entities, case-scoped relationship graphs, structural network analytics, Isolation Forest anomaly priorities, grounded AI summaries, and human-reviewed PDF reports.

> **Analytical Guardrail:** InvestiGraph AI assists human analysts with prioritization and provenance tracking. Anomaly scores and centrality metrics are statistical signals, not evidence of guilt or legal attribution, and all findings require explicit human review.

[![CI Pipeline](https://github.com/Tejas190605/InvestiGraphAI/actions/workflows/ci.yml/badge.svg)](https://github.com/Tejas190605/InvestiGraphAI/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)

---

## Key Implemented Features

- **Evidence Ingestion & Provenance (`backend/app/services/evidence.py`):** CSV/JSON upload validation, SHA-256 checksum generation, UUID-scoped storage, and canonical `evidence_records` normalization.
- **Entity Resolution (`backend/app/services/entity_resolution.py`):** Identifier normalization (phones, emails, IPs, wallets, devices, accounts), exact identifier grouping, and fuzzy `difflib.SequenceMatcher` match candidates for analyst approval/rejection.
- **Graph Projection & Fallback Analytics (`backend/app/services/graph_analytics.py`):** Optional Neo4j Cypher projection with automatic `NetworkX` fallback (`PageRank`, degree centrality, Louvain community detection, shortest paths, and transaction-chain rules).
- **Explainable ML Anomaly Prioritization (`backend/app/services/anomaly_detection.py`):** `StandardScaler` + `IsolationForest(n_estimators=200)` across 15 entity features with `INSUFFICIENT_DATA` guarding when fewer than 5 entities exist.
- **Grounded AI Copilot (`backend/app/ai/assistant.py`):** Case-scoped read-only retrieval tools, prompt-injection boundaries treating evidence as untrusted text, citation verification, and deterministic `FakeLLMProvider` fallback when Ollama is offline.
- **Human Review & PDF Reporting (`backend/app/services/finding_engine.py`, `report_builder.py`):** Rule-based candidate findings with non-accusatory language validation, human `CONFIRM`/`REJECT` review states, and versioned `ReportLab` PDF reports.
- **Security & Access Control:** Argon2id password hashing, JWT access tokens + HttpOnly refresh cookies, `ADMIN` / `ANALYST` / `VIEWER` RBAC, case-membership IDOR checks, and archived-case write restrictions.

---

## Architecture

```mermaid
flowchart LR
    UI["Next.js 15 + React 19 UI"] -->|REST + Bearer JWT| API["FastAPI API (/api/v1)"]
    API --> DB["SQLite (Default) or PostgreSQL 16"]
    API --> ER["Entity Resolution (Normalization + difflib)"]
    API -.->|Optional| NEO["Neo4j 5 Property Graph"]
    API --> NX["NetworkX Analytics Fallback"]
    API --> ML["scikit-learn Isolation Forest"]
    API --> LLM["Ollama (Optional) / FakeLLM Fallback"]
    API --> PDF["Human Review + ReportLab PDF"]
```

For full pipeline, data-model, and guardrail details, see [docs/TECHNICAL_OVERVIEW.md](docs/TECHNICAL_OVERVIEW.md).

---

## Quick Start (Windows PowerShell — Native Setup)

No Docker, PostgreSQL, Neo4j, or Ollama server is required to run locally: SQLite, NetworkX, and `FakeLLMProvider` run out-of-the-box.

### Prerequisites

- Python `3.12.x`
- Node.js `22.x` and `pnpm` `9.x`

### 1. Clone and Configure

```powershell
git clone https://github.com/Tejas190605/InvestiGraphAI.git
cd InvestiGraphAI
Copy-Item .env.example .env
```

### 2. Backend Setup, Migrations & Synthetic Demo Data

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"

# Run Alembic migrations (defaults to sqlite:///./data/investigraph.db)
$env:JWT_SECRET = "local-dev-secret-change-in-production-32bytes"
alembic upgrade head

# Seed 25 synthetic demonstration cases & 125 entities (plus CASE-DEMO-001)
python -m app.cli.demo_data

# Start FastAPI backend
uvicorn app.main:app --reload --port 8000
```

> **Note:** To remove the synthetic demo case later, run `python -m app.cli.demo_data --reset`.

### 3. Frontend Setup (New Terminal)

```powershell
cd frontend
pnpm install
pnpm dev
```

Open `http://localhost:3000/login` and sign in with the seeded synthetic demo credentials:
- **Username:** `demo_investigator`
- **Password:** `DemoPassword123!`

### Optional: Docker Compose (PostgreSQL + Neo4j + Ollama)

If you want PostgreSQL 16, Neo4j 5, and Ollama running via containers:

```powershell
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.cli.demo_data
```

---

## Environment Variables

| Variable | Required | Default / Example | Purpose |
|---|---|---|---|
| `DATABASE_URL` | No | `sqlite:///./data/investigraph.db` | Relational database URL (PostgreSQL 16 in Docker/prod) |
| `JWT_SECRET` | Yes (prod) | Dev placeholder in `.env.example` | Secret for HS256 JWT signing |
| `CORS_ORIGINS` | No | `http://localhost:3000,http://127.0.0.1:3000` | Allowed browser origins |
| `NEXT_PUBLIC_API_URL` | No | `http://localhost:8000` | Backend origin used by Next.js services (`NEXT_PUBLIC_API_BASE_URL` also supported) |
| `NEO4J_URI` | Optional | `bolt://neo4j:7687` | Enables Neo4j property graph (falls back to NetworkX when unset/offline) |
| `OLLAMA_BASE_URL` | Optional | `http://ollama:11434` | Enables local Ollama inference (falls back to `FakeLLMProvider` when unset/offline) |

---

## Screenshots (Synthetic `CASE-DEMO-001`)

| Cases Dashboard | Case Command Center |
|---|---|
| ![Investigation Cases](docs/screenshots/01_cases_list.png) | ![Case Command Center](docs/screenshots/02_case_overview.png) |

| ML Anomaly Prioritization | Case Findings & Review |
|---|---|
| ![Anomaly Detection](docs/screenshots/04_anomaly_detection.png) | ![Case Findings](docs/screenshots/06_findings_review.png) |

| Grounded AI Copilot | Structural Graph Analytics |
|---|---|
| ![AI Copilot](docs/screenshots/05_ai_copilot.png) | ![Graph Analytics](docs/screenshots/03_graph_analytics.png) |

---

## Testing & Verification

```powershell
# Backend test suite
cd backend
.\.venv\Scripts\python.exe -m pytest

# Frontend typecheck, lint & production build
cd ..\frontend
pnpm typecheck
pnpm lint
pnpm build
```

---

## Known Limitations

- Anomaly scores and graph centrality metrics indicate statistical patterns in ingested data; they do not establish wrongdoing or legal attribution.
- Isolation Forest scoring requires at least `5` canonical entities in a case (`INSUFFICIENT_DATA` otherwise).
- When Ollama is offline, the AI assistant returns deterministic retrieved-context summaries via `FakeLLMProvider` rather than open-ended LLM generation.
- When Neo4j is not configured or unprojected, the Graph Analytics workspace shows `PROJECTION: STALE` and `0` analyzed nodes until evidence/entities are projected.

---

## Supporting Documentation

- [Technical Overview](docs/TECHNICAL_OVERVIEW.md) — Architecture, pipeline, algorithms, and boundaries
- [API Reference](docs/API.md) — Endpoint contracts under `/api/v1`
- [Database Schema](docs/DATABASE.md) — SQLAlchemy models and Alembic migrations
- [Security Audit](docs/SECURITY_AUDIT.md) — RBAC, IDOR, upload validation, and prompt-injection checks
- [Evaluation Report](docs/EVALUATION.md) — Synthetic benchmark and ML configuration

## License

Released under the [MIT License](LICENSE).
