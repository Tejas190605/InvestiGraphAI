# InvestiGraph AI v1.0.0 — Release Notes

**Release Title:** InvestiGraph AI v1.0.0 — Initial Public Release
**Tag:** `v1.0.0`
**Target Branch:** `main` / `master`

---

## 🌟 Release Highlights

InvestiGraph AI is an open-source, portfolio-grade digital evidence correlation and investigation platform. This v1.0.0 release includes:

- **Evidence Ingestion & Forensic Integrity:** Ingests CSV/JSON evidence (CDRs, financial transfers, IP logs, device logins) with row-level validation and **SHA-256 integrity checksums**.
- **Deterministic & Candidate Entity Resolution:** Exact and RapidFuzz fuzzy candidate matching across phone numbers, emails, IP addresses, and device IDs with candidate approval workflows.
- **Dual-Engine Property Graph:** Neo4j 5 property graph projections, Cypher shortest-path traversals (`max_depth=5`), and transparent **NetworkX runtime fallback** (`networkx-fallback`).
- **Explainable ML Anomaly Detection:** Scikit-learn `IsolationForest` model scoring entities based on multi-dimensional feature deviations with 0.0–1.0 Investigation Priority ratings.
- **Grounded GraphRAG AI Copilot:** Read-only database retrieval tools (`Ollama` / `FakeLLMProvider`) featuring interactive citation source chips (`[ENT-XXXX]`, `[EVD-XXXX]`).
- **Human Findings & PDF Reporting:** Rule-based candidate lead generator, analyst confirmation audit trail, and programmatic `ReportLab` PDF report renderer stamped with SHA-256 evidence snapshot checksums.
- **Multi-Tenant Security Architecture:** Case-isolated SQL/Cypher queries (`WHERE case_id = :case_id`), JWT RBAC authorization (`ADMIN`, `ANALYST`, `VIEWER`), and prompt injection defense.

---

## 🧪 Verification Baseline

- **Backend Pytest Suite:** **106 PASSED, 0 FAILED** (42.18s)
- **Frontend TypeScript Check:** **STRICT PASSED (0 errors)**
- **Frontend Production Build:** **COMPILED CLEAN (11.6s)**
- **Git Formatting Hygiene:** **PASSED clean (0 warnings)**
- **Demo Reset & Seeding:** **100% Idempotent** (`CASE-DEMO-001`)

---

## ⚙️ Service Fallback Matrix

| Service | Mode | Fallback Mechanics |
|---------|------|-------------------|
| **PostgreSQL 16** | **Required** | Primary ACID application persistence. Defaults to standalone SQLite for CLI runs. |
| **Neo4j 5 Graph** | **Optional** | Automatically falls back to **`NetworkX`** runtime analytics engine if Neo4j is offline. |
| **Ollama Local AI** | **Optional** | Automatically falls back to **`FakeLLMProvider`** returning grounded evidence summaries if Ollama is offline. |

---

## 🚀 Quick Start

```bash
git clone https://github.com/user/InvestiGraphAI.git
cd InvestiGraphAI
cp .env.example .env
docker compose up -d
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.cli.demo_data --reset
```
Navigate to `http://localhost:3000/login` (`demo_investigator` / `DemoPassword123!`).
