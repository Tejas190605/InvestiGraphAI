# InvestiGraph AI — Project Summary & Architecture Overview

> **Notice**: InvestiGraph AI is a portfolio-grade, production-inspired digital evidence correlation and investigation platform.

## System Architecture

```
                    ┌─────────────────┐
                    │  Evidence Input │
                    └────────┬────────┘
                             ↓
                    Validation / Parsing
                             ↓
                    Normalization
                             ↓
                    Entity Resolution
                             ↓
                    PostgreSQL Canonical Data
                             ↓
                    Neo4j Graph Projection
                             ↓
             ┌───────────────┴───────────────┐
             ↓                               ↓
      Graph Analytics                  ML Anomaly Detection
             ↓                               ↓
             └───────────────┬───────────────┘
                             ↓
                    Grounded GraphRAG AI
                             ↓
                    Investigation Findings
                             ↓
                     Human Review
                             ↓
                    Investigation Reports
```

## Key Technologies

- **Frontend**: Next.js 15, React 19, TypeScript, Tailwind CSS, Cytoscape.js.
- **Backend**: FastAPI, Pydantic, SQLAlchemy, Pandas, NetworkX, scikit-learn, ReportLab.
- **Database**: PostgreSQL (application state), Neo4j (graph topology with NetworkX fallback).
- **AI/ML**: Ollama / local LLMs with safe FakeLLM fallback; Isolation Forest anomaly detection.

## Key Technical Achievements

- **94 Automated Backend Tests** passing cleanly.
- **Strict TypeScript & Next.js Build** clean.
- **Complete IDOR & RBAC Case Isolation**.
- **Evidence-Grounded Findings & Neutral Language Policy**.
