# InvestiGraph AI — System Architecture Specification

## 1. System Topology Overview

```
                               ┌─────────────────────────┐
                               │    Next.js 15 Frontend  │
                               │  (Level 0–2 Dark UI)    │
                               └────────────┬────────────┘
                                            │
                                      REST / JSON
                                            │
                               ┌────────────▼────────────┐
                               │     FastAPI Backend     │
                               │  (Auth, RBAC, IDOR, API)│
                               └──────┬─────┬─────┬──────┘
                                      │     │     │
                 ┌────────────────────┘     │     └────────────────────┐
                 ▼                          ▼                          ▼
      ┌────────────────────┐     ┌────────────────────┐     ┌────────────────────┐
      │   PostgreSQL 16    │     │   Neo4j 5 Graph    │     │  Ollama Local AI   │
      │  Relational State  │     │   Node Topology    │     │  Read-Only GraphRAG│
      └──────────┬─────────┘     └──────────┬─────────┘     └──────────┬─────────┘
                 │                          │                          │
                 └────────────┬─────────────┴─────────────┬────────────┘
                              │                           │
                              ▼                           ▼
                   ┌────────────────────┐      ┌────────────────────┐
                   │ NetworkX Analytics │      │ scikit-learn ML    │
                   │ (Fallback Engine)  │      │ (Isolation Forest) │
                   └──────────┬─────────┘      └──────────┬─────────┘
                              │                           │
                              └─────────────┬─────────────┘
                                            │
                                            ▼
                               ┌─────────────────────────┐
                               │  Human Finding Review   │
                               │ & ReportLab PDF Engine  │
                               └─────────────────────────┘
```

---

## 2. Data Responsibilities & Ownership Matrix

| System / Engine | Data Responsibility | Key Entities / Tables | Persistence Characteristics |
|-----------------|---------------------|-----------------------|----------------------------|
| **PostgreSQL 16** | Application state, case metadata, user authentication, raw evidence, entity candidate pairs, human findings, and PDF report metadata | `cases`, `users`, `evidence`, `evidence_records`, `entities`, `entity_candidates`, `investigation_findings`, `ml_runs`, `anomaly_scores`, `reports` | Primary ACID relational database. Defaults to SQLite (`./data/investigraph.db`) for standalone CLI executions. |
| **Neo4j 5 Community** | Property graph topology, entity-relationship projections, multi-hop shortest paths (`max_depth=5`), and Cypher neighborhood traversals | `Entity` nodes, `EvidenceRecord` nodes, `TRANSFERRED_TO`, `CALLED`, `LOGGED_INTO` relationships | In-memory graph index backed by persistent volumes. NetworkX fallback used if offline. |
| **NetworkX** | Standalone graph analytics engine computing PageRank, degree centrality, betweenness centrality, and Louvain community clusters | Graph projections in memory | In-memory Python graph computation fallback engine. |
| **scikit-learn** | Unsupervised ML anomaly detection computing Isolation Forest decision functions and normalized risk scores | `ml_runs`, `anomaly_scores` | Scores and feature indicators persisted to PostgreSQL. |
| **Ollama / FakeLLM** | Grounded GraphRAG AI assistant executing read-only database tools and returning evidence citation chips | `assistant_conversations`, `assistant_messages` | Read-only context retrieval; FakeLLM fallback operates offline. |

---

## 3. Case Isolation & Security Boundaries

- **IDOR Protection:** All database queries require explicit `case_id` filtering (`WHERE case_id = :case_id`).
- **Graph Isolation:** Graph projections and Cypher queries constrain node traversals to nodes matching the authorized `case_id`.
- **AI Tool Boundaries:** The AI copilot operates under strict read-only tool limits (`search_entities`, `get_entity_detail`, `get_entity_neighbors`, `find_shortest_path`, `search_case_evidence`). It has no database write access.
- **Evidence Integrity:** Incoming files are hashed via **SHA-256** upon ingestion. Checksums are recorded in PostgreSQL and stamped on generated PDF reports.

---

## 4. Phase 1–16 Architecture Status

- **Phase 1 — Infrastructure Foundation:** FastAPI backend, Next.js frontend, Pydantic settings, health check endpoints, logging, request IDs.
- **Phase 2 — Authentication & RBAC:** Argon2id password hashing, JWT token rotation, `ADMIN`, `ANALYST`, and `VIEWER` roles.
- **Phase 3 — Case Management:** Case CRUD, member assignment, status transition rules, soft archiving, IDOR case authorization.
- **Phase 4 — Evidence Pipeline:** File upload, validation engine (CDR, IP_LOG, TRANSACTION, SOCIAL_MEDIA), SHA-256 checksum calculation, normalization engine.
- **Phase 5 — Entity Resolution:** Identifier normalization, exact & fuzzy `difflib.SequenceMatcher` matching, Candidate Match review, canonical profile merging.
- **Phase 6 — Neo4j Graph Engine:** Parameterized Cypher property graph projection, neighborhood queries, shortest path calculation (`max_depth=5`).
- **Phase 7 — Graph Analytics:** PageRank centrality, degree hubs, Louvain community clusters, timeline transaction chains, transparent NetworkX fallback (`networkx-fallback`).
- **Phase 8 — ML Anomaly Detection:** Scikit-learn `IsolationForest` model, 15 feature indicators, 0.0–1.0 Investigation Priority scoring, explainable risk indicator cards.
- **Phase 9 — Grounded GraphRAG AI Assistant:** `BaseLLMProvider` abstraction (`OllamaProvider` local model, `FakeLLMProvider` deterministic adapter), read-only tool registry, prompt injection defense, interactive citation chips (`[ENT-XXXX]`, `[EVD-XXXX]`).
- **Phase 10 — Investigation Reporting & Findings:** Rule-based finding engine, human review confirmation workflow (`CONFIRM`/`REJECT`), ReportLab PDF generator with SHA-256 evidence snapshot checksums.
- **Phase 11 — Investigation Findings & Case Intelligence:** Candidate lead generation, analyst audit trails, fingerprint deduplication.
- **Phase 12 — Production Hardening & Evaluation:** Benchmark evaluation suites, security audit, IDOR isolation verification.
- **Phase 13 — Visual Design System:** 3-Level Surface Hierarchy (`#07090e`, `#0d1117`, `#131922`), precision typography (`Inter`, `JetBrains Mono`).
- **Phase 13.5 — UI/UX Art Direction:** Command Palette (`Cmd + K`), slide-out inspector drawers, responsive laptop viewports (1280px-1920px).
- **Phase 14 — Product Demonstration & Portfolio Readiness:** Synthetic demo case generator (`app.cli.demo_data`), 5-minute technical product walkthrough (`docs/DEMO_GUIDE.md`), technical architecture documentation.
- **Phase 15 — Deployment, Reproducibility & CI/CD:** `docker-compose.yml` orchestration, GitHub Actions CI pipeline (`ci.yml`), helper scripts (`scripts/demo.ps1`, `scripts/demo.sh`), deployment guides.
- **Phase 15.5 — Release Validation:** Idempotent demo reset, database cascade cleanup, health diagnostic probes, release checklist.
- **Phase 16 — Public Portfolio Release:** Open-source repository quality, portable markdown documentation index, technology stack matrix, feature matrix, portfolio summary.
