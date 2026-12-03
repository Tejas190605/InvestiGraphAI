# InvestiGraph AI — Technology Stack Specification

This document details the software libraries, frameworks, database systems, and infrastructure tools powering **InvestiGraph AI**.

---

## 1. Core Frameworks & Runtimes

| Component | Technology | Version | Purpose |
|-----------|------------|---------|---------|
| **Backend Runtime** | Python | `3.12.x` | Core application process and analytical engine |
| **Backend Framework** | FastAPI | `^0.115` | High-performance asynchronous REST API framework |
| **Data Validation** | Pydantic | `^2.10` | Request/response schema validation and settings |
| **Frontend Runtime** | Node.js | `^22.x` | JavaScript runtime engine for frontend tools |
| **Frontend Framework** | Next.js | `^15.5` | React 19 App Router server rendering and static page generation |
| **Package Manager** | pnpm | `^9.x` / `^11.x` | Fast, deterministic disk-space efficient package management |

---

## 2. Persistence & Data Infrastructure

| Layer | System | Role | Fallback Mechanics |
|-------|--------|------|-------------------|
| **Relational Database** | PostgreSQL 16 | ACID application state, case data, user RBAC, evidence records, and findings | Standalone SQLite default (`./data/investigraph.db`) for CLI runs |
| **Graph Database** | Neo4j 5 Community | Property graph node topology, Cypher neighborhood traversals, and shortest path | NetworkX runtime fallback (`networkx-fallback`) |
| **Graph Analytics** | Neo4j GDS / NetworkX | PageRank centrality, degree centrality, betweenness, Louvain communities | Automatic transparent fallback to NetworkX when GDS is offline |
| **ORM & Migrations** | SQLAlchemy 2.0 / Alembic | Python SQL toolkit, declarative models, and database schema migrations | None |

---

## 3. Analytics, ML & AI Engines

| Library / Tool | Role | Implementation Details |
|----------------|------|------------------------|
| **NetworkX** | Graph Analytics | Computes PageRank, Louvain community clusters, and timeline transaction chains |
| **scikit-learn** | ML Anomaly Detection | `IsolationForest` ($n\_estimators=200$) score modeling and min-max normalization |
| **Pandas** | Data Processing | Tabular evidence normalization, CSV parsing, and aggregations |
| **Ollama** | Local LLM Server | Local AI inference engine (`llama3.2` model via HTTP endpoint) |
| **FakeLLMProvider** | AI Fallback Adapter | Deterministic offline LLM provider returning grounded evidence summaries when Ollama is offline |
| **ReportLab** | Document Generation | Programmatic PDF report rendering with SHA-256 evidence snapshot checksums |

---

## 4. Frontend UI & Data Visualization

| Library | Version | Purpose |
|---------|---------|---------|
| **React** | `^19.1` | User interface component library |
| **Tailwind CSS** | `^3.4` | Utility-first styling enforcing Level 0–2 surface hierarchy |
| **Graph Workspace** | Custom React + Tailwind | Interactive node-relationship inspection, type filtering, and shortest-path UI |
| **Recharts** | `^3.10` | Data visualization charts (timeline area charts, anomaly distribution bar charts) |
| **SVG Icons** | Custom (`components/ui/icons.tsx`) | Lightweight inline vector iconography |

---

## 5. Security & Infrastructure

| Tool | Purpose |
|------|---------|
| **Argon2id** | Cryptographically secure password hashing (`argon2-cffi`) |
| **PyJWT** | Encrypted JSON Web Token generation and validation |
| **Docker Compose** | Multi-container orchestration (`backend`, `frontend`, `postgres`, `neo4j`, `ollama`) |
| **GitHub Actions** | Automated CI pipeline executing `pytest`, `tsc`, `next build`, and `git diff` checks |
