# Changelog

All notable changes to **InvestiGraph AI** are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-08-26

### Added
- **Infrastructure & App Shell:** FastAPI asynchronous backend, Next.js 15 App Router frontend, Pydantic settings, health/readiness endpoints, structured logging, request ID tracking (`X-Request-ID`).
- **Authentication & RBAC:** Argon2id password hashing, JWT access token & revocable refresh token rotation, role hierarchy (`ADMIN`, `ANALYST`, `VIEWER`).
- **Case Management:** Case CRUD, member management, human-friendly `case_id` generator (`CASE-0001`), status workflow state transitions, soft archiving, IDOR case authorization.
- **Evidence Laboratory:** CSV/JSON evidence parser, row-level validation engine, record fingerprinting, SHA-256 integrity hash calculation, duplicate evidence rejection (`HTTP 409`).
- **Entity Resolution Engine:** E.164 phone, email, IP, wallet, and device identifier normalization, exact & RapidFuzz fuzzy candidate matching, candidate review approval workflow (`CONFIRM`/`REJECT`), canonical profile merging.
- **Neo4j Property Graph Engine:** Parameterized Cypher property graph projection, neighborhood traversals, shortest path calculation (`max_depth=5`), NetworkX fallback (`networkx-fallback`).
- **Graph Analytics Engine:** PageRank structural centrality ranking, degree hubs, Louvain community clusters, timeline transaction chains, analytics overview metrics.
- **ML Anomaly Detection:** Scikit-learn `IsolationForest` model ($n\_estimators=200$), min-max score normalization ($0.0–1.0$), 8 explainable risk indicators (`HIGH_RAPID_VELOCITY`, `HIGH_FAN_OUT`), 0.0–1.0 Investigation Priority scoring.
- **Grounded GraphRAG AI Copilot:** Read-only database retrieval tools, intent classifier, context builder, prompt injection defense, output validator, interactive citation source chips (`[ENT-XXXX]`, `[EVD-XXXX]`), `FakeLLMProvider` offline adapter.
- **Case Findings & Human Review:** Rule-based candidate lead generator, fingerprint deduplication, analyst confirmation workflow with rationale notes and audit logging.
- **Investigation Reporting:** Programmatic `ReportLab` PDF report rendering with SHA-256 evidence snapshot checksums, report versioning, and download endpoints.
- **Visual Design System & UX:** 3-Level Surface Hierarchy (`#07090e`, `#0d1117`, `#131922`), Command Palette (`Cmd + K`), inspector drawers, service diagnostics panel (`/status`).
- **Deployment & CI/CD:** Docker Compose multi-container orchestration (`docker-compose.yml`), GitHub Actions automated CI workflow (`.github/workflows/ci.yml`), cross-platform demo scripts (`scripts/demo.ps1`, `scripts/demo.sh`).

### Security
- Complete IDOR protection across all backend REST endpoints (`WHERE case_id = :case_id`).
- Strict JWT role authorization enforcing read-only `VIEWER` restrictions on mutating endpoints.
- Read-only graph query validation protecting against prompt injection database mutations.
- Zero committed secrets or hardcoded passwords; safe development configuration template (`.env.example`).

### Documentation
- Created **[README.md](README.md)** featuring Quick Start guide, architectural topology diagram, and documentation index.
- Authored **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**, **[docs/PORTFOLIO_SUMMARY.md](docs/PORTFOLIO_SUMMARY.md)**, **[docs/TECH_STACK.md](docs/TECH_STACK.md)**, **[docs/FEATURE_MATRIX.md](docs/FEATURE_MATRIX.md)**, **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**, **[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)**, **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)**, and **[docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md)**.
