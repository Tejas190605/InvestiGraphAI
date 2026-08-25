# InvestiGraph AI — Feature Implementation Matrix

This matrix documents the implementation status, persistence layers, test coverage, and fallback mechanisms for all platform capabilities across **Phases 1 through 16**.

---

## Feature Implementation Matrix

| Phase | Feature Capability | Backend Component | Frontend Component | Persistence | Automated Tests | Fallback Mechanics | Status |
|-------|-------------------|-------------------|--------------------|-------------|-----------------|-------------------|--------|
| **Phase 1** | **Infrastructure & App Shell** | FastAPI (`main.py`) | Next.js App Router | Environment | pytest (Health tests) | Standalone local dev | **VERIFIED** |
| **Phase 2** | **Authentication & RBAC** | `auth_service.py` | `AuthProvider` | PostgreSQL `users`, `roles` | pytest (Auth tests) | Seed admin/analyst users | **VERIFIED** |
| **Phase 3** | **Case Management** | `case_service.py` | `CaseWorkspace` | PostgreSQL `cases`, `case_members` | pytest (Case tests) | Soft archiving | **VERIFIED** |
| **Phase 4** | **Evidence Laboratory** | `evidence_service.py` | `EvidenceWorkspace` | PostgreSQL `evidence`, Filesystem | pytest (Evidence tests) | SHA-256 integrity checks | **VERIFIED** |
| **Phase 5** | **Entity Resolution** | `entity_resolution.py` | `EntityWorkspace` | PostgreSQL `entities`, `candidates` | pytest (Entity tests) | Match Candidate human approval | **VERIFIED** |
| **Phase 6** | **Neo4j Graph Engine** | `graph_service.py` | `GraphWorkspace` (Cytoscape) | Neo4j 5 Graph DB | pytest (Graph tests) | NetworkX fallback | **VERIFIED** |
| **Phase 7** | **Graph Analytics** | `graph_analytics.py` | `GraphAnalyticsWorkspace` | Neo4j GDS / PostgreSQL | pytest (Analytics tests) | `networkx-fallback` | **VERIFIED** |
| **Phase 8** | **ML Anomaly Detection** | `anomaly_detection.py` | `AnomalyWorkspace` | PostgreSQL `ml_runs`, `anomaly_scores` | pytest (ML tests) | Small-data safety fallback | **VERIFIED** |
| **Phase 9** | **Grounded GraphRAG AI** | `assistant_service.py` | `AssistantWorkspace` | PostgreSQL `conversations`, `messages` | pytest (AI tests) | `FakeLLMProvider` | **VERIFIED** |
| **Phase 10** | **Investigation Reporting** | `report_service.py` | `ReportWorkspace` | PostgreSQL `reports`, Filesystem PDF | pytest (Report tests) | SHA-256 evidence snapshot | **VERIFIED** |
| **Phase 11** | **Human Case Findings** | `finding_engine.py` | `FindingsWorkspace` | PostgreSQL `findings`, `reviews` | pytest (Finding tests) | Fingerprint deduplication | **VERIFIED** |
| **Phase 12** | **Production Hardening** | Security & IDOR middleware | `ServiceStatusPanel` | PostgreSQL & Neo4j | pytest (106 tests) | Rate limiting & error masking | **VERIFIED** |
| **Phase 13** | **Visual Design System** | Theme Tokens | Level 0–2 Surfaces | CSS Tokens | tsc & build clean | Vanilla CSS tokens | **VERIFIED** |
| **Phase 13.5** | **UI/UX Art Direction** | Layout Components | Command Palette & Drawers | Local Component State | tsc & build clean | Accessible drawer esc keys | **VERIFIED** |
| **Phase 14** | **Portfolio Readiness** | `demo_data` CLI | Case Header Pipeline Bar | PostgreSQL & Neo4j | 106 pytest tests | `CASE-DEMO-001` seed | **VERIFIED** |
| **Phase 15** | **Deployment & CI/CD** | `docker-compose.yml` | `ci.yml` Workflow | Compose Volumes | CI Workflow | Portable docker scripts | **VERIFIED** |
| **Phase 15.5** | **Release Validation** | `reset_demo_data` Cascade | Health Probes | PostgreSQL / SQLite | 106 pytest tests | Idempotent demo reset | **VERIFIED** |
| **Phase 16** | **Public Portfolio Release** | Portable Config | Documentation Index | Clean Repository | 106 pytest + tsc + build | Complete relative docs | **VERIFIED** |

---

## Legend & Status Definitions

- **`VERIFIED`**: Code implemented, passing 100% of automated unit/integration tests, clean typecheck, clean Next.js build, and verified in runtime.
- **`CONFIGURATION VERIFIED`**: Docker Compose / CI workflow YAML structure validated as syntactically correct.
- **`BLOCKED`**: Service requires optional local container daemon (e.g. Docker Engine, Neo4j container, Ollama local daemon) not running on the local host.
