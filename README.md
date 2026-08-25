# InvestiGraph AI — Digital Evidence Correlation & Investigation Platform

> **InvestiGraph AI is a portfolio-grade digital investigation workbench that transforms heterogeneous evidence into canonical entities, multi-relational graphs, structural analytics, explainable anomaly priorities, grounded AI-assisted analysis, human-reviewed findings, and auditable investigation reports.**

[![Backend Tests](https://img.shields.io/badge/pytest-106%20PASSED-emerald?style=for-the-badge&logo=pytest)](backend)
[![Frontend Typecheck](https://img.shields.io/badge/TypeScript-STRICT%20PASSED-blue?style=for-the-badge&logo=typescript)](frontend)
[![Build Status](https://img.shields.io/badge/Next.js%2015-BUILD%20SUCCESS-black?style=for-the-badge&logo=nextdotjs)](frontend)
[![CI Pipeline](https://img.shields.io/badge/CI-CONFIGURED-purple?style=for-the-badge&logo=githubactions)](.github/workflows/ci.yml)
[![Design System](https://img.shields.io/badge/Design%20System-LEVEL%200--2%20SURFACES-3dd3b2?style=for-the-badge)](docs/DESIGN_SYSTEM.md)

---

## 🎯 Executive Overview

InvestiGraph AI assists intelligence analysts and investigators in correlating complex multi-source evidence (Call Detail Records, financial transaction logs, IP access logs, device logins). It automates entity resolution, builds multi-relational Neo4j graph networks, computes PageRank and Louvain structural analytics, calculates Isolation Forest ML anomaly scores, queries a local grounded GraphRAG AI copilot, and compiles human-confirmed findings into versioned PDF reports.

> **Key Rule:** InvestiGraph AI **assists analysts; it never determines guilt or identity**. All AI statements are grounded with explicit citation chips, and all findings require human review.

---

## 🚀 Quick Start & Reproducibility

### Option A: Docker Compose (Recommended)

1. **Clone Repository & Copy Environment Configuration:**
   ```bash
   git clone https://github.com/user/InvestiGraphAI.git
   cd InvestiGraphAI
   cp .env.example .env
   ```

2. **Start Services via Docker Compose:**
   ```bash
   docker compose up -d
   ```

3. **Run Migrations & Seed Synthetic Case (`CASE-DEMO-001`):**
   ```bash
   docker compose exec backend alembic upgrade head
   docker compose exec backend python -m app.cli.demo_data --reset
   ```

4. **Access Applications:**
   - **Frontend Workbench:** `http://localhost:3000/login`
   - **Credentials:** `demo_investigator` / `DemoPassword123!`

---

### Option B: Local Virtualenv Setup

1. **Backend Setup:**
   ```bash
   cd backend
   python -m venv .venv
   # Activate .venv (Windows: .venv\Scripts\activate | Linux: source .venv/bin/activate)
   python -m pip install -e ".[dev]"
   alembic upgrade head
   python -m app.cli.demo_data --reset
   uvicorn app.main:app --reload --port 8000
   ```

2. **Frontend Setup:**
   ```bash
   cd frontend
   pnpm install
   pnpm dev
   ```

---

## 🏗️ System Architecture & Services

```
                                  [ RAW EVIDENCE ]
                  (CDR CSV, IP Logs, Bank Statements, Device Files)
                                         │
                                         ▼
                             ┌───────────────────────┐
                             │ Evidence Ingestion &  │
                             │ SHA-256 Validation    │
                             └───────────┬───────────┘
                                         │
                                         ▼
                             ┌───────────────────────┐
                             │  Entity Resolution    │
                             │ (Exact/Fuzzy Matching)│
                             └───────────┬───────────┘
                                         │
                   ┌─────────────────────┴─────────────────────┐
                   ▼                                           ▼
       ┌───────────────────────┐                   ┌───────────────────────┐
       │   PostgreSQL 16 DB    │                   │   Neo4j Graph Engine  │
       │ (Cases, Entities, DB) │                   │ (Node Topology, GDS)  │
       └───────────┬───────────┘                   └───────────┬───────────┘
                   │                                           │
                   ▼                                           ▼
       ┌───────────────────────┐                   ┌───────────────────────┐
       │  scikit-learn ML      │                   │ NetworkX Analytics    │
       │  (Isolation Forest)   │                   │ (PageRank, Louvain)   │
       └───────────┬───────────┘                   └───────────┬───────────┘
                   │                                           │
                   └─────────────────────┬─────────────────────┘
                                         │
                                         ▼
                             ┌───────────────────────┐
                             │ Local GraphRAG Copilot│
                             │ (Ollama / Read-Only)  │
                             └───────────┬───────────┘
                                         │
                                         ▼
                             ┌───────────────────────┐
                             │ Human Finding Review  │
                             │ & PDF Report Generator│
                             └───────────────────────┘
```

---

## ⚙️ Service Fallback Architecture

| Service | Mode | Fallback Behavior |
|---------|------|-------------------|
| **PostgreSQL 16** | **Required** | Primary application persistence (Cases, Entities, Evidence, Users). Defaults to local SQLite for standalone CLI runs. |
| **Neo4j 5 Graph** | **Optional** | Gracefully falls back to **NetworkX** runtime analytics engine if Neo4j is offline. |
| **Ollama Local AI** | **Optional** | Gracefully falls back to **`FakeLLMProvider`** returning grounded evidence summaries if Ollama is offline. |

---

## 🧪 Testing & CI Verification

The repository enforces automated quality checks via GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)):

```powershell
# 1. Run Backend Test Suite (106 tests passed)
cd backend
.venv\Scripts\python.exe -m pytest

# 2. Run Frontend Typecheck
cd frontend
npx.cmd tsc --noEmit

# 3. Run Frontend Production Build
cd frontend
npm.cmd run build

# 4. Run Code Hygiene Check
git diff --check
```

---

## 📚 Technical Documentation Index

- **[Portfolio Summary](docs/PORTFOLIO_SUMMARY.md)** — Comprehensive engineering narrative.
- **[System Architecture](docs/ARCHITECTURE.md)** — Data ownership, component boundaries, and pipeline flow.
- **[Technology Stack Matrix](docs/TECH_STACK.md)** — Detailed framework, database, and library specifications.
- **[Feature Implementation Matrix](docs/FEATURE_MATRIX.md)** — Feature status across Phases 1–16.
- **[Release Checklist](docs/RELEASE_CHECKLIST.md)** — Comprehensive audit checklist across Sections A–Q.
- **[Deployment Guide](docs/DEPLOYMENT.md)** — Docker Compose, environment settings, and health probes.
- **[Local Development Setup](docs/DEVELOPMENT.md)** — Virtualenv, pnpm, Alembic migrations, and demo data.
- **[Troubleshooting Guide](docs/TROUBLESHOOTING.md)** — Diagnostics for port conflicts and service fallbacks.
- **[5-Minute Technical Product Walkthrough](docs/DEMO_GUIDE.md)** — Timed investigation demonstration script.
- **[Design System Specification](docs/DESIGN_SYSTEM.md)** — Surface levels, typography, and card policies.
- **[Security & RBAC Audit](docs/SECURITY_AUDIT.md)** — Security boundaries, IDOR, and AI safety rules.
- **[AI & ML Evaluation Metrics](docs/EVALUATION.md)** — Grounded GraphRAG and Isolation Forest benchmarks.
