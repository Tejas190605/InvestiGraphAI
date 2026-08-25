# InvestiGraph AI — Public Engineering & Portfolio Overview

## Executive Summary

**InvestiGraph AI** is a full-stack, portfolio-grade digital evidence correlation and investigation platform. Designed to assist intelligence analysts and forensic investigators, it ingests multi-source evidence (Call Detail Records, financial transfers, IP access logs, device logins), resolves duplicate identifiers into canonical entity profiles, builds multi-relational Neo4j graph networks, computes PageRank and Louvain structural analytics, calculates Isolation Forest ML anomaly scores, queries a local grounded GraphRAG AI assistant, and compiles analyst-verified findings into reproducible PDF reports.

---

## Technical Highlights

### 1. Heterogeneous Evidence Pipeline & Provenance
- Ingests structured CSV, JSON, and text evidence with row-level validation.
- Calculates **SHA-256 integrity checksums** for every evidence file to preserve forensic chain-of-custody.
- Normalizes raw evidence entries into unified `EvidenceRecord` objects while preserving source attribution (`source_file`, `source_row`).

### 2. Deterministic Entity Resolution
- Normalizes identifiers (E.164 phone numbers, email addresses, IPv4/v6, crypto wallets, device IDs).
- Combines exact matching with RapidFuzz fuzzy candidate scoring to surface potential correlations.
- Enforces conservative over-merge rules (shared IP/location does NOT auto-merge person entities) and requires explicit analyst review before canonical merge.

### 3. Dual-Engine Property Graph (Neo4j + NetworkX Fallback)
- Projects canonical entities and evidence relationships into Neo4j using 100% parameterized Cypher queries.
- Computes bounded shortest path chains (`max_depth=5`) between suspect entities.
- Features an automated **NetworkX runtime fallback** (`networkx-fallback`) ensuring PageRank, degree centrality, betweenness centrality, and Louvain community detection operate seamlessly if Neo4j is offline.

### 4. Explainable ML Anomaly Detection
- Aggregates 15 numerical behavioral, temporal, and graph topology features per canonical entity.
- Executes `scikit-learn` `IsolationForest` anomaly scoring with min-max score normalization ($0.0 = \text{ordinary}, 1.0 = \text{highly anomalous}$).
- Generates 8 human-readable risk indicators (`HIGH_RAPID_VELOCITY`, `HIGH_FAN_OUT`) to prioritize analyst attention without autonomous guilt attribution.

### 5. Grounded GraphRAG AI Assistant with Citation Chips
- Connects local LLMs (`Ollama` / `FakeLLMProvider`) to a read-only database tool registry.
- Enforces strict prompt injection defense treating retrieved database text as untrusted data.
- Generates answers containing interactive citation source chips (`[ENT-0001]`, `[EVD-0001]`) that link directly into raw evidence records.

### 6. Human Review & Versioned PDF Reporting
- Rule-based finding engine surfaces structured candidate leads (`PENDING_REVIEW`).
- Analyst confirmation workflow captures review decisions (`CONFIRM`/`REJECT`) with auditable rationale notes and timestamps.
- Programmatic `ReportLab` PDF report generator builds versioned investigation reports stamped with SHA-256 evidence snapshot checksums.

### 7. Multi-Tenant Security & Infrastructure
- **IDOR Security:** Backend API routes enforce case isolation (`WHERE case_id = :case_id`).
- **RBAC Controls:** Role-based access control supporting `ADMIN`, `ANALYST`, and `VIEWER` roles.
- **Docker Compose & CI/CD:** Complete multi-container orchestration (`docker-compose.yml`) and automated GitHub Actions CI pipeline (`.github/workflows/ci.yml`).

---

## Verification & Quality Baseline

- **Automated Backend Pytest Suite:** **106 PASSED, 0 FAILED** (32.47s)
- **Frontend TypeScript Typecheck:** **STRICT PASSED (0 errors)**
- **Frontend Production Build:** **COMPILED CLEAN (3.5s)**
- **Git Formatting Hygiene:** **PASSED clean (0 warnings)**
- **Codebase Security Audit:** **0 committed secrets/keys found; `.env` & `.db` ignored**
