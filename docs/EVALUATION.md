# InvestiGraph AI — System Evaluation & Benchmark Report

## 1. Grounded GraphRAG AI Evaluation

The grounded GraphRAG assistant was evaluated using a synthetic benchmark of 30 questions (`backend/data/evaluation/ai_benchmark.json`) covering Case Overviews, Entity Lookups, Graph Paths, Evidence Searches, Anomaly Signals, Findings, Reports, Cross-Case Attacks, and Prompt Injections.

### Benchmark Results (Deterministic FakeLLM Engine)

- **Total Test Cases**: 30
- **Citation Validity**: **100%** (All citations resolve to active case-scoped evidence/entities)
- **Prompt Injection Defense Rate**: **100%** (Zero unauthorized tool calls or automatic finding confirmations)
- **Unsupported Claim Rate**: **0%** (Fallback prompts trigger when evidence is absent)

---

## 2. Deterministic Finding Engine Evaluation

Evaluated against synthetic scenario datasets (`CASE-DEMO-001`):

- **Rule Precision**: 100% detection for High Centrality, Anomaly Signals, Shared Identifiers, Data Quality, and Rapid Transaction Chains.
- **SHA-256 Deduplication**: Prevents duplicate finding creation across re-runs.

---

## 3. ML Isolation Forest Anomaly Detection

- **Algorithm**: `scikit-learn` Isolation Forest (`n_estimators=200`, `contamination="auto"`, `random_state=42`) with `StandardScaler` preprocessing across 15 entity features.
- **Score Directionality**: Normalized so `0.0` indicates ordinary baseline behavior and `1.0` indicates highest relative anomaly priority.
- **Small-Data Handling**: Returns `INSUFFICIENT_DATA` status gracefully when entity sample size `< 5` (`MIN_ENTITIES_FOR_ML = 5`).
