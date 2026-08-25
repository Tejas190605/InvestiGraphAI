# InvestiGraph AI — Product Screenshot Gallery Specification

This document details the visual interface layout, analyst interaction workflow, and key UI callouts for all 10 core workspaces in **InvestiGraph AI**.

---

## 1. Case Command Center (`/cases/[id]`)
- **Workspace Purpose:** Central operational overview displaying case banner, signal metrics grid, recent findings feed, and the **Pipeline Readiness Bar**.
- **Key Callouts:**
  - Compact overview stat cards (Evidence files: 1, Canonical Entities: 3, High-Priority Anomaly: 1).
  - Pipeline Readiness Bar (`EVIDENCE ✓` | `ENTITY RESOLUTION ✓` | `GRAPH ENGINE ✓` | `ANALYTICS ✓` | `ANOMALY SIGNAL` | `HUMAN FINDINGS` | `PDF REPORT`).
  - Active status indicator (`ACTIVE`) and investigation type badge (`FINANCIAL`).

---

## 2. Evidence Laboratory (`/cases/[id]` → Evidence Tab)
- **Workspace Purpose:** Ingestion and verification laboratory displaying uploaded evidence files, file record counts, parsing status, and SHA-256 integrity checksums.
- **Key Callouts:**
  - Tabular data grid listing `synthetic_transactions_cdr.csv`.
  - 1-click **SHA-256 Copy** button (`112233445566...`).
  - Slide-out raw record inspector drawer displaying source row provenance.

---

## 3. Entity Resolution Workspace (`/cases/[id]` → Entities Tab)
- **Workspace Purpose:** Canonical entity management, identifier mapping, and side-by-side Candidate Match review.
- **Key Callouts:**
  - Match Candidate card surfacing pair between `ACC-1001` and `ACC-1002`.
  - Explicit match signal callout: `Shared device log in DEV-8821 within 10-minute window` (`Match Rule: FUZZY`, `Confidence: 88%`).
  - Action buttons: **Approve Link** and **Reject Pair**.

---

## 4. Graph Canvas (`/cases/[id]` → Graph Canvas Tab)
- **Workspace Purpose:** Interactive property graph visualization canvas powered by Cytoscape.js and Cypher queries.
- **Key Callouts:**
  - Property graph node styling with entity type color badges (`ACCOUNT`, `PHONE`, `DEVICE`).
  - Shortest path toolbar (`Source: ENT-DEMO-101`, `Target: ENT-DEMO-103`).
  - Slide-out node inspector displaying degree centrality and evidence references.

---

## 5. Graph Analytics Dashboard (`/cases/[id]` → Graph Analytics Tab)
- **Workspace Purpose:** Network topology analytics metrics including PageRank structural ranking, Louvain community detection, transaction patterns, and timeline activity.
- **Key Callouts:**
  - Analytics engine status badge: `ENGINE: NETWORKX-FALLBACK` (or `NEO4J_GDS`).
  - PageRank centrality leaderboard table (Top entity: `ENT-DEMO-101`).
  - Louvain community cluster cards and Recharts daily activity timeline.

---

## 6. ML Anomaly Priority Workspace (`/cases/[id]` → Anomaly Detection Tab)
- **Workspace Purpose:** Unsupervised `scikit-learn` `IsolationForest` anomaly prioritization ranking.
- **Key Callouts:**
  - Notice banner: *"Anomaly scores prioritize entities for analyst review; they do not establish wrongdoing."*
  - Top lead card (`ENT-DEMO-101`, Anomaly Score: `91.0%`, Priority: `HIGH`).
  - Feature indicator breakdown drawer (`HIGH_RAPID_VELOCITY`, `HIGH_FAN_OUT`).

---

## 7. Grounded AI Copilot (`/cases/[id]` → AI Copilot Tab)
- **Workspace Purpose:** Local GraphRAG assistant workspace providing evidence-grounded responses with citation chips.
- **Key Callouts:**
  - 3-column desktop layout (Session Sidebar \| Message Thread \| Evidence Sources Panel).
  - Quick prompt pill button *"Summarize this case evidence and main leads."*
  - Interactive citation source chips (`[ENT-DEMO-101]`, `[EVD-DEMO-01]`) opening raw evidence records in drawer.

---

## 8. Case Findings Workspace (`/cases/[id]` → Case Findings Tab)
- **Workspace Purpose:** Rule-based finding engine leads and human review decision workflow.
- **Key Callouts:**
  - Finding lead card: `Rapid Multi-Hop Financial Chain` (Severity: `HIGH`, Status: `PENDING_REVIEW`).
  - Review decision modal with rationale notes textarea and action selection (`CONFIRM` / `REJECT`).
  - Analyst review audit trail log in drawer.

---

## 9. Investigation Report Workspace (`/cases/[id]` → Reports Tab)
- **Workspace Purpose:** Programmatic `ReportLab` PDF report generation, versioning, and download.
- **Key Callouts:**
  - Report history table displaying report ID (`RPT-DEMO-001`), version `v1.0`, and creation timestamp.
  - 1-click **Download PDF** action button.
  - PDF preview modal displaying cover metadata and SHA-256 evidence snapshot checksums.

---

## 10. Service Diagnostics Control Panel (`/status`)
- **Workspace Purpose:** Production infrastructure control surface monitoring latency probes.
- **Key Callouts:**
  - Service probes grid: PostgreSQL (`HEALTHY`), Neo4j (`HEALTHY` or `OFFLINE`), GDS (`NOT_INSTALLED`), Ollama (`HEALTHY` or `OFFLINE`).
  - Active response time latency badges and system storage availability.
