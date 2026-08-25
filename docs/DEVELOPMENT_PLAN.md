# Development Plan

## Delivery approach

Complete one stable, tested phase at a time. No feature advances while its required validation is failing.

| Phase | Objective | Core outcome |
| --- | --- | --- |
| 1. Foundation | Establish runnable development skeleton | Monorepo, Next.js, FastAPI, Compose, configuration, health checks, logging |
| 2. Authentication | Secure access control | JWT login/logout/refresh, protected routes, ADMIN/ANALYST/VIEWER roles |
| 3. Case management | Manage investigations | Case CRUD, archive, dashboard |
| 4. Evidence pipeline | Safely accept structured evidence | CSV/JSON validation, deduplication, normalization, SHA-256, statuses |
| 5. Entity resolution | Surface uncertain correlations | Entities, Potential Matches, confidence, possible associations |
| 6. Graph engine | Build and query evidence graph | Neo4j projection, provenance, graph API |
| 7. Graph UI | Investigate graph interactively | Cytoscape workspace, filters, search, details |
| 8. Analytics | Identify graph and transaction patterns | Centrality, communities, shared IP/device, transfer patterns, timeline |
| 9. ML | Rank unusual behaviour | Feature extraction, Isolation Forest, configurable risk scoring |
| 10. Explainable AI | Explain evidence-backed results safely | Summaries, explanations, controlled read-only Cypher, fallback |
| 11. Reporting | Export analyst-reviewed findings | Evidence-backed PDF reports |
| 12. Security and QA | Harden and verify | RBAC verification, validation, audit logs, rate limiting, tests, review |
| 13. Deployment | Reproduce the demo | Compose, CI, deterministic demo data, documentation |

## Phase 1 acceptance criteria

- **IMPLEMENTED:** repository layout, frontend/backend foundations, version pins, environment template, Compose topology, API health/readiness endpoints, request IDs, logging, error contract, backend tests, and CI definition.
- **PLANNED VALIDATION:** frontend lint/type/build requires local Node 22; Compose validation/startup requires Docker Desktop.

## Phase 2 acceptance criteria

- **IMPLEMENTED:** Argon2id password hashing, JWT access token & revocable refresh token, `/auth/login`, `/auth/refresh`, `/auth/logout`, `/auth/me`, backend RBAC role hierarchy (ADMIN, ANALYST, VIEWER), development test endpoints (`/auth/test/*`), Alembic migration (`0001_authentication_schema.py`), development seed users script (`seed_development_users.py`), frontend login page (`/login`), authentication state context (`AuthProvider`), protected application routes redirecting to `/login`, and comprehensive backend/frontend automated tests.

## Phase 3 acceptance criteria

- **IMPLEMENTED:** `cases` and `case_members` database schema, human-friendly `case_id` generator (e.g. `CASE-0001`, `CASE-0042`), Case CRUD REST endpoints (`GET/POST /cases`, `GET/PATCH/DELETE /cases/{case_id}`), Case Member Management (`GET/POST /cases/{case_id}/members`, `PATCH/DELETE /cases/{case_id}/members/{user_id}`), search and filter pagination, status workflow transition rules (`NEW` -> `ACTIVE` -> `UNDER_REVIEW` -> `COMPLETED` -> `ARCHIVED`), soft archive deletion, IDOR security enforcement, mass-assignment protection, case list scoping by membership, seed data for demo case `CASE-0042` (Operation ShadowLink), frontend case list page (`/cases`), create case form (`/cases/new`), case workspace (`/cases/[id]`) with active Overview tab and phase-gated workspace tab placeholders, and 22 passing automated pytest unit/integration tests.

## Phase 4 acceptance criteria

- **IMPLEMENTED:** `evidence` and `evidence_records` database schema, Alembic migration (`0003_evidence_schema.py`), human-friendly `evidence_id` generator (e.g. `EVD-0001`), secure local filesystem file storage abstraction (`StorageService`), SHA-256 integrity calculation, duplicate evidence rejection (`HTTP 409 DUPLICATE_EVIDENCE`), CSV and JSON parsing engines, schema validation engine for CDR, IP_LOG, TRANSACTION, and SOCIAL_MEDIA source types, record fingerprinting duplicate detection, normalization engine mapping raw inputs into canonical `EvidenceRecord` items, IDOR case evidence authorization, sample datasets (`data/examples/*.csv`, `.json`), interactive frontend evidence workspace (`/cases/[id]/evidence`), and 29 passing automated pytest unit/integration tests.

## Phase 5 acceptance criteria

- **IMPLEMENTED:** `entities`, `entity_identifiers`, `entity_aliases`, and `entity_candidates` database schema, Alembic migration (`0004_entity_resolution_schema.py`), human-friendly `entity_id` generator (e.g. `ENT-0001`), dedicated identifier normalization engine (`entity_normalization.py` covering E.164/Indian phone numbers, email, IPv4/v6, wallet, device, and name), Entity Resolution Service (`entity_resolution.py`), deterministic exact matching, RapidFuzz/`difflib` fuzzy candidate matching with thresholds (HIGH >= 0.90, REVIEW_REQUIRED 0.75-0.89, <0.75 ignored), cross-evidence candidate generation, conservative over-merge prevention rules (shared IP/location does NOT auto-merge person entities), itemized feature-based match explanations, analyst review workflow (`CONFIRMED`/`REJECTED`), manual entity merge with complete provenance retention, case authorization & IDOR enforcement across all entity endpoints, REST API endpoints (`/cases/{case_id}/entity-resolution/run`, `/cases/{case_id}/entities`, `/cases/{case_id}/entities/stats`, `/cases/{case_id}/entities/{entity_id}`, `/cases/{case_id}/entity-candidates`, `/entity-candidates/{candidate_id}`, `/cases/{case_id}/entities/{entity_id}/merge`), interactive frontend entities workspace (`EntityWorkspace`) integrated into `/cases/[id]`, side-by-side candidate review modal, entity detail drawer, 33 passing automated backend pytest cases, clean frontend typecheck (`tsc --noEmit`), linting (`eslint .`), and Next.js production build (`npm run build`).

## Phase 6 acceptance criteria

- **IMPLEMENTED:** `Neo4jClient` driver/session abstraction, configurable `neo4j_database` setting, `GraphRepository` with 100% parameterized Cypher queries, strict relationship type and node subtype allowlists, `GraphProjectionService` mapping PostgreSQL entities and evidence records into Neo4j nodes and edges with complete evidence provenance (`case_id`, `evidence_id`, `evidence_record_id`, `source`, `source_row`, `source_record_id`, `timestamp`, `confidence`), idempotent `MERGE` projections preventing duplicate graph clutter, object-level case isolation authorization checks across all endpoints, read-only `VIEWER` role projection restrictions, bounded neighborhood queries (depth 1 to 3), bounded shortest path queries (max depth 5), stale projection flag computation (`is_stale`), dependency-unavailable error responses when Neo4j is offline, REST endpoints (`POST /cases/{case_id}/graph/project`, `GET /cases/{case_id}/graph`, `GET /cases/{case_id}/graph/entities/{entity_id}`, `GET /cases/{case_id}/graph/neighborhood/{entity_id}`, `GET /cases/{case_id}/graph/path`, `GET /cases/{case_id}/graph/stats`), interactive Cytoscape Graph Workspace UI (`GraphWorkspace`) integrated into `/cases/[id]`, object inspector drawer, shortest path finder panel, stale graph warning banner, 41 passing backend pytest unit tests, clean frontend typecheck (`tsc --noEmit`), linting (`eslint .`), and Next.js production build (`npm run build`).

## Phase 7 acceptance criteria

- **IMPLEMENTED:** Graph Analytics Repository (`graph_analytics.py`), Graph Analytics Service (`graph_analytics.py`), PageRank structural importance ranking algorithm (top-N 1-100, entity type filter, min score filter), Degree Centrality (total, in-degree, out-degree), Betweenness Centrality (bridge entity identification with safe bounded computation), Community Detection (neutral Louvain/Leiden or NetworkX greedy modularity clusters), Transaction Pattern Analysis (High-Value Transfers, Repeated Transfers, Rapid Chains 24h window, Fan-In, Fan-Out), Timeline Analytics (daily activity aggregation, date range filters), Entity Analytics Detail Profile, Analytics Overview Dashboard aggregation, dual analytics engine architecture with GDS detection and transparent NetworkX fallback (`networkx-fallback`), case access authorization & IDOR isolation across all analytics endpoints, REST API endpoints (`/cases/{case_id}/analytics/*`), interactive Next.js Graph Analytics Workspace (`GraphAnalyticsWorkspace`) with stat cards, top entity importance tables, community cluster cards, transaction pattern tabs, Recharts activity timeline area chart, entity inspection drawer, 52 passing backend pytest unit tests, clean frontend typecheck (`tsc --noEmit`), linting (`eslint .`), and Next.js production build (`npm run build`).

## Phase 8 acceptance criteria

- **IMPLEMENTED:** Alembic migration (`0005_ml_anomaly_schema.py`), `ml_runs` and `anomaly_scores` database tables, `MLFeatureExtractor` (`ml_features.py`) aggregating 15 numerical behavioral, temporal, value, and graph topology features per canonical entity, `AnomalyDetectionService` (`anomaly_detection.py`) executing `scikit-learn` `IsolationForest` (`n_estimators=200`, `contamination="auto"`, `random_state=42`), min-max score normalization to 0.0–1.0 `anomaly_score`, 8 deterministic rule-based risk indicators (`HIGH_VALUE_ACTIVITY`, `RAPID_TRANSACTION_BURST`, `HIGH_FAN_OUT`, `HIGH_FAN_IN`, `HIGH_GRAPH_CENTRALITY`, `UNUSUAL_ACTIVITY_CONCENTRATION`, `HIGH_VALUE_RATIO_ELEVATED`, `HIGH_TRANSACTION_VOLUME`), 0.0–1.0 **Investigation Priority** rating (`LOW`, `MODERATE`, `HIGH`, `VERY_HIGH`), human-readable feature explanations, small-data policy handling ($\le 4$ entities returning `INSUFFICIENT_DATA`), reproducible ML run versioning metadata (`entity_anomaly_detector` v1.0), server-side case authorization & IDOR isolation across all anomaly endpoints, read-only VIEWER analysis execution restriction (`HTTP 403`), REST API endpoints (`/cases/{case_id}/anomalies/*`), interactive Next.js Anomaly Workspace UI (`AnomalyWorkspace`) with overview stat cards, sortable lead ranking table, Recharts score distribution bar chart, slide-out lead inspection drawer with feature deviations, 60 passing backend pytest unit/integration tests, clean frontend typecheck (`tsc --noEmit`), linting (`eslint .`), and Next.js production build (`npm run build`).

## Phase 9 acceptance criteria

- **IMPLEMENTED:** Alembic migration (`0006_ai_assistant_schema.py`), `assistant_conversations` and `assistant_messages` database tables, `BaseLLMProvider` abstraction, `OllamaProvider` local model integration via HTTP (`httpx`), `FakeLLMProvider` deterministic offline test adapter, controlled retrieval tool registry `tool_registry.py` (`get_case_overview`, `search_entities`, `get_entity_detail`, `get_entity_neighbors`, `find_shortest_path`, `get_entity_evidence`, `search_case_evidence`, `get_entity_analytics`, `get_transaction_patterns`, `get_timeline`, `get_anomaly_summary`, `get_anomaly_detail`), deterministic intent classifier (`intent.py`), context builder with citation source mapping (`context_builder.py`), strict prompt injection defense treating retrieved evidence text as UNTRUSTED DATA, post-generation groundedness & language validator (`validator.py`), read-only case-isolated security policy, REST API endpoints (`/cases/{case_id}/assistant/*`), interactive Next.js AI Assistant Workspace UI (`AssistantWorkspace`) with session sidebar, quick prompt pills, message bubble rendering, clickable citation source chips, 69 passing backend pytest unit/integration cases, clean frontend typecheck (`tsc --noEmit`), linting (`eslint .`), and Next.js production build (`npm run build`).

## MVP sequence

Login -> create case -> upload CSV -> validate -> normalize -> create entities -> create Neo4j graph -> display graph -> detect anomalies -> show findings and timeline -> explain finding -> generate PDF.

## Priority clarification

The specification's priority table labels PDF reports as V1, while the defined MVP workflow and the user kickoff require PDF generation in the MVP. The later explicit user kickoff is treated as the controlling requirement: reporting is included in the MVP path, while full V1 hardening remains staged.
