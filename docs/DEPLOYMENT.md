# InvestiGraph AI — Deployment & Reproducibility Guide

This guide details containerized deployment, environment management, health probes, and runtime service fallbacks for **InvestiGraph AI**.

---

## 1. System Architecture

```
                    ┌─────────────────────────┐
                    │     Next.js Frontend    │
                    │     (Port 3000)         │
                    └────────────┬────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │     FastAPI Backend     │
                    │     (Port 8000)         │
                    └──────┬───────────┬──────┘
                           │           │
                 ┌─────────┘           └───────────┐
                 ▼                                 ▼
      ┌────────────────────┐            ┌────────────────────┐
      │   PostgreSQL 16    │            │  Neo4j 5 Engine    │
      │   (Port 5432)      │            │  (Port 7474/7687)  │
      └────────────────────┘            └────────────────────┘
```

---

## 2. Docker Compose Deployment

### Quick Start (Docker)

1. **Clone & Configure:**
   ```bash
   git clone https://github.com/user/InvestiGraphAI.git
   cd InvestiGraphAI
   cp .env.example .env
   ```

2. **Start Core Services:**
   ```bash
   docker compose up -d
   ```

3. **Run Database Migrations & Seed Demo Case (`CASE-DEMO-001`):**
   ```bash
   docker compose exec backend alembic upgrade head
   docker compose exec backend python -m app.cli.demo_data --reset
   ```

4. **Access the Workbench:**
   - **Frontend UI:** `http://localhost:3000`
   - **Backend API Docs:** `http://localhost:8000/docs`
   - **Neo4j Browser:** `http://localhost:7474`
   - **Credentials:** `demo_investigator` / `DemoPassword123!`

---

## 3. Environment Variable Specification

| Variable | Required? | Default / Example | Purpose |
|----------|-----------|-------------------|---------|
| `APP_ENV` | Yes | `development` | Deployment environment mode (`development`, `production`) |
| `APP_LOG_LEVEL` | Yes | `INFO` | Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `DATABASE_URL` | Yes | `postgresql+psycopg://...` | PostgreSQL 16 database connection string |
| `JWT_SECRET` | Yes | `investigraph_dev_secret...` | JWT secret key (must be changed for production) |
| `NEO4J_URI` | Optional | `bolt://neo4j:7687` | Neo4j bolt connection URI (NetworkX fallback if offline) |
| `NEO4J_USERNAME` | Optional | `neo4j` | Neo4j authentication username |
| `NEO4J_PASSWORD` | Optional | `investigraph_dev_only` | Neo4j authentication password |
| `OLLAMA_BASE_URL` | Optional | `http://ollama:11434` | Ollama local AI HTTP endpoint (FakeLLM fallback if offline) |
| `NEXT_PUBLIC_API_URL` | Optional | `http://localhost:8000` | Public API endpoint accessed by browser client (`NEXT_PUBLIC_API_BASE_URL` also supported) |

---

## 4. Service Fallback Architecture

InvestiGraph AI is built with graceful fallbacks so local environments function reliably even when optional components are offline:

- **Neo4j Offline / Unavailable:** The system automatically switches graph analytics to **`networkx-fallback`**. Relational evidence, entity resolution, findings, and PDF reporting operate without interruption.
- **Neo4j GDS Unavailable:** If Neo4j GDS is missing, the backend uses standard Cypher or NetworkX algorithms seamlessly.
- **Ollama Offline / Unavailable:** The AI Copilot uses **`FakeLLMProvider`** to return deterministic, safe responses grounded in case data.

---

## 5. Health & Readiness Probes

- `GET /health`: Complete service diagnostics JSON (`postgresql`, `neo4j`, `gds`, `ollama`, `storage`).
- `GET /health/live`: Liveness probe (`HTTP 200 OK` if process is alive).
- `GET /health/ready`: Readiness probe (`HTTP 200 OK` if PostgreSQL and evidence storage are healthy; returns `HTTP 503` if required dependencies fail).
