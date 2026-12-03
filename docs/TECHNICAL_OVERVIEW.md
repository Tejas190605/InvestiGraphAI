# InvestiGraph AI — Technical Overview

This document summarizes the implemented architecture, data flow, algorithms, security boundaries, and known limitations of **InvestiGraph AI**.

---

## 1. System Architecture

```mermaid
flowchart LR
    UI["Next.js 15 Frontend (React 19, Tailwind, Recharts)"]
    API["FastAPI REST API (/api/v1, Argon2 + JWT RBAC)"]
    DB["PostgreSQL 16 or SQLite (SQLAlchemy + Alembic)"]
    ER["Entity Resolution (Normalization + difflib)"]
    NEO["Neo4j 5 Property Graph (Optional)"]
    NX["NetworkX Analytics (Fallback & PageRank / Louvain)"]
    ML["scikit-learn Isolation Forest (200 trees)"]
    LLM["Grounded AI Assistant (Ollama Optional / FakeLLM Fallback)"]
    PDF["Human Finding Review + ReportLab PDF"]

    UI -->|REST JSON + Bearer JWT| API
    API --> DB
    API --> ER
    ER --> DB
    API -.->|When configured| NEO
    API --> NX
    API --> ML
    API --> LLM
    API --> PDF
```

---

## 2. Evidence-to-Report Pipeline

1. **Evidence Ingestion (`backend/app/services/evidence.py`):** Accepts CSV and JSON files (up to `MAX_UPLOAD_SIZE_MB`), computes a SHA-256 checksum, sanitizes storage filenames into UUID paths, and normalizes rows into `evidence_records`.
2. **Entity Resolution (`backend/app/services/entity_resolution.py`):** Normalizes phone, email, IP, device, wallet, and account identifiers, groups exact identifier matches into `CanonicalEntity` profiles, and scores potential fuzzy matches using `difflib.SequenceMatcher` for human review (`Approve` / `Reject`).
3. **Graph Projection & Fallback (`backend/app/services/graph.py`, `graph_analytics.py`):** Projects case-scoped entities and relationships into Neo4j when `NEO4J_URI` is configured and reachable. When Neo4j or GDS is unavailable, analytics (`PageRank`, degree centrality, Louvain community clusters, shortest paths, and transaction-pattern detection) run on in-memory `NetworkX` projections.
4. **Anomaly Prioritization (`backend/app/services/anomaly_detection.py`):** Extracts 15 case-level entity features (`ml_features.py`), applies `StandardScaler`, and fits `IsolationForest(n_estimators=200, random_state=42)`. If a case has fewer than `MIN_ENTITIES_FOR_ML = 5` entities, the service records `INSUFFICIENT_DATA` instead of fabricating scores.
5. **Grounded AI Copilot (`backend/app/ai/assistant.py`):** Uses read-only retrieval tools scoped to the authorized `case_id`, wraps retrieved evidence as untrusted data, validates citations against real case records, and falls back to `FakeLLMProvider` (deterministic context summary) when `OLLAMA_BASE_URL` is offline.
6. **Human Review & PDF Reporting (`backend/app/services/finding_engine.py`, `report_builder.py`):** Deterministic rules generate candidate findings with neutral-language validation (`FindingValidator` rejects accusatory terms). Confirmed findings and evidence SHA-256 checksums are compiled into versioned `ReportLab` PDFs.

---

## 3. Security & Authorization Boundaries

- **Authentication:** Argon2id password hashing (`argon2-cffi`), short-lived HS256 JWT access tokens (`15` min default), and HttpOnly refresh cookies.
- **RBAC & IDOR Protection:** `ADMIN`, `ANALYST`, and `VIEWER` roles plus explicit `CaseMember` checks on case, evidence, entity, graph, anomaly, finding, assistant, and report endpoints.
- **Archived Case Restrictions:** Archived cases block mutating writes while preserving read-only audit inspection.
- **Safe Storage & Diagnostics:** UUID-scoped upload storage prevents path traversal; `/api/v1/health` omits credentials and database URLs.

---

## 4. Known Limitations

- **Statistical Signals Only:** High PageRank or Isolation Forest anomaly scores prioritize entities for human review and never establish guilt or identity.
- **Small-Sample ML Constraint:** Cases with fewer than 5 entities skip Isolation Forest scoring (`INSUFFICIENT_DATA`).
- **Single-Case Graph Scope:** Analytics operate per case rather than cross-case global entity linkage to preserve tenant/case isolation.
- **Offline AI Fallback:** Without a running local Ollama instance, assistant responses summarize retrieved case context deterministically via `FakeLLMProvider`.
