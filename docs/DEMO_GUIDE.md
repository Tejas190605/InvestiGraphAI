# InvestiGraph AI — 5-Minute Technical Product Walkthrough

## Purpose
This document provides a structured 5-minute technical walkthrough of **InvestiGraph AI** for portfolio demonstrations, architectural reviews, and product evaluations. It demonstrates multi-source evidence ingestion, entity resolution, Neo4j graph reasoning, Isolation Forest ML anomaly detection, grounded GraphRAG AI analysis with citations, human finding review, and reproducible PDF report generation.

---

## 5-Minute Demonstration Sequence

```
00:00 ─── Login & Case Workspace Overview
00:30 ─── Evidence Laboratory & SHA-256 Checksums
01:00 ─── Entity Resolution & Match Candidate Review
01:30 ─── Neo4j Graph Canvas & Shortest Path Reasoning
02:15 ─── Structural Graph Analytics (PageRank, Communities)
02:45 ─── ML Anomaly Detection (Isolation Forest Feature Signals)
03:15 ─── Grounded AI Copilot (GraphRAG with Evidence Citations)
04:00 ─── Human Finding Review & Analyst Decision Trail
04:30 ─── PDF Report Generation & Infrastructure Control Panel
```

---

### Step 1: Login & Case Workspace Overview (`00:00 - 00:30`)
- **Target URL:** `http://localhost:3000/login` → `http://localhost:3000/cases/CASE-DEMO-001`
- **User Credentials:** `demo_investigator` / `DemoPassword123!`
- **Action:** Open `Operation Synthetic Nexus (CASE-DEMO-001)`. Point out the **Pipeline Readiness Bar** and signal summary grid (5 evidence records, 3 canonical entities, 1 candidate match, high priority anomaly).
- **Technical Architecture Note:** *"InvestiGraph AI is built as a portfolio-grade digital investigation workbench. It transforms raw multi-source evidence into explainable graph intelligence and human-verified findings."*

---

### Step 2: Evidence Laboratory (`00:30 - 01:00`)
- **Action:** Click `Evidence` tab. Highlight data grid table showing `synthetic_transactions_cdr.csv`, file record counts, and SHA-256 hash checksums (`112233445566...`). Click **Inspect Records** to open raw record provenance in the drawer.
- **Technical Architecture Note:** *"All incoming evidence (CDRs, financial transfers, device logs) goes through validated parsing. SHA-256 hashes ensure forensic integrity from ingestion to report generation."*

---

### Step 3: Entity Resolution (`01:00 - 01:30`)
- **Action:** Click `Entities` tab. Switch sub-tab to **Match Candidates**. Show candidate match pair between `ACC-1001` and `ACC-1002` triggered by rule `Shared device log in DEV-8821 within 10-minute window`. Click **Approve Link** to resolve.
- **Technical Architecture Note:** *"Our deterministic entity resolution engine links separate identifiers into canonical profiles using exact and fuzzy matching. Candidates require explicit analyst approval before canonical merge."*

---

### Step 4: Graph Canvas & Shortest Path (`01:30 - 02:15`)
- **Action:** Click `Graph Canvas` tab. Click **Project Graph to Neo4j**. Type Source ID `ENT-DEMO-101` and Target ID `ENT-DEMO-103` in the toolbar and click **Find Path**.
- **Technical Architecture Note:** *"Resolved entities are projected into Neo4j as a multi-relational graph. The shortest path algorithm computes multi-hop connection chains across entities, accounts, and devices."*

---

### Step 5: Structural Graph Analytics (`02:15 - 02:45`)
- **Action:** Click `Graph Analytics` tab. Show PageRank centrality table (Top entity: `ENT-DEMO-101`), Louvain community clusters, and activity timeline.
- **Technical Architecture Note:** *"We calculate PageRank centrality and Louvain community detection to pinpoint structural hubs and isolated clusters. If Neo4j GDS is offline, NetworkX provides a seamless runtime fallback."*

---

### Step 6: ML Anomaly Detection (`02:45 - 03:15`)
- **Action:** Click `Anomaly Detection` tab. Highlight top anomalous entity `ENT-DEMO-101` (Score: `91.0%`, Priority: `HIGH`). Click **Inspect Breakdown** to view feature indicators (`HIGH_RAPID_VELOCITY`).
- **Technical Architecture Note:** *"An Isolation Forest model scores entities based on multi-dimensional feature deviations. Scores are explainable risk indicators that prioritize analyst attention without autonomous attribution."*

---

### Step 7: Grounded AI Assistant (GraphRAG) (`03:15 - 04:00`)
- **Action:** Click `AI Copilot` tab. Click quick question button *"Summarize this case evidence and main leads."* Show response with clickable citation chips (`[ENT-DEMO-101]`, `[EVD-DEMO-01]`). Click a citation chip to open raw evidence provenance in the inspector drawer.
- **Technical Architecture Note:** *"Our local GraphRAG copilot executes read-only parameterized retrieval against Neo4j and PostgreSQL. Every statement includes explicit citation chips linking directly back to raw evidence records."*

---

### Step 8: Human Finding Review (`04:00 - 04:30`)
- **Action:** Click `Case Findings` tab. Inspect finding `Rapid Multi-Hop Financial Chain`. Click **Review**, select `CONFIRM FINDING (VERIFIED LEAD)`, enter analyst note `"Verified via device DEV-8821 login correlation"`, and click **Submit Decision**.
- **Technical Architecture Note:** *"Automated signals become structured findings requiring human review. Analysts confirm or reject leads with auditable notes and timestamps."*

---

### Step 9: PDF Report & Control Panel (`04:30 - 05:00`)
- **Action:** Click `Reports` tab. Click **Generate Case Report**, then click **Download PDF**. Navigate to `System Status` in sidebar to display PostgreSQL, Neo4j, GDS, and Ollama latency probes.
- **Technical Architecture Note:** *"Finally, confirmed leads and evidence provenance are compiled into a versioned, reproducible PDF report stamped with SHA-256 hashes."*

---

## Architecture & System Exploration Q&A

| Question | Architectural Answer |
|----------|----------------------|
| **What makes this more than a CRUD dashboard?** | *"InvestiGraph AI combines multi-source evidence parsing, deterministic entity resolution, Neo4j graph topology, Isolation Forest ML anomaly detection, grounded GraphRAG retrieval, human review audit trails, and PDF generation into one unified pipeline."* |
| **How do you prevent AI hallucinations?** | *"The AI assistant runs under strict prompt boundaries with read-only parameterized database queries. Answers are constrained to retrieved context, and every claim requires validated citation chips."* |
| **What happens if Neo4j or Ollama goes offline?** | *"The system uses graceful fallbacks: NetworkX replaces Neo4j for graph analytics, PostgreSQL maintains relational queries, and FakeLLM takes over if Ollama is unavailable. The core platform never crashes."* |
| **How is multi-tenant security enforced?** | *"API routes enforce case-scoped SQL queries (`WHERE case_id = :id`) and JWT RBAC authorization (`ANALYST`, `ADMIN`). Graph queries restrict traversal to nodes tagged with the authorized `case_id`."* |
