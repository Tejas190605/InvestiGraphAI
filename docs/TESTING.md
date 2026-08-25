# Testing Strategy

## Quality targets

- Backend coverage: at least 70%.
- Critical services: at least 85%.
- Prefer meaningful behavior tests over artificial coverage inflation.

## Test layers

| Layer | Planned coverage |
| --- | --- |
| Backend unit | Parsers, validators, normalization, entity resolution, graph transformations, scoring, anomaly detection |
| Backend integration | FastAPI with PostgreSQL and Neo4j boundaries |
| API | Authentication, authorization, cases, evidence, graph, analysis, reports |
| Frontend | ESLint, strict TypeScript checks, build; Playwright for login, case creation, upload, graph, filters, findings, reports |
| Infrastructure | Compose configuration, service health checks, CI build validation |

## Phase 1 checks

```powershell
pnpm lint
pnpm typecheck
pnpm build
python -m pytest
docker compose config
```

When Docker is available, Phase 1 also runs Compose startup and API/frontend health checks. The current machine does not have Docker available, so that verification is pending environment setup rather than silently skipped.

**IMPLEMENTED (Phase 1, 2, 3, 4, 5, 6, 7, 8 & 9):** pytest coverage for health, readiness, request-ID behavior, structured errors, password hashing (Argon2id), login credentials, inactive users, token expiration/validation, refresh token revocation, `/auth/me`, RBAC role hierarchy enforcement across ADMIN, ANALYST, and VIEWER roles, Case CRUD, IDOR security enforcement, Case Member management, Evidence Upload (CSV, JSON), SHA-256 integrity calculation, duplicate evidence rejection (`HTTP 409`), file security & size limits, CSV/JSON parsing, CDR/IP/Transaction validation, normalization to canonical `EvidenceRecord` instances, provenance preservation, IDOR case evidence authorization, identifier normalization, exact & fuzzy candidate matching, candidate review workflow, manual entity merge, Neo4j connectivity abstraction, unconfigured/unavailable fallback handling, parameterized Cypher security allowlists, case-scoped tenant isolation, VIEWER read-only projection restriction, graph projection service, neighborhood & shortest path queries, PageRank structural importance algorithm, degree centrality, betweenness centrality, Louvain/Leiden community detection, transaction pattern analysis, timeline analytics aggregations, analytics overview dashboard, top-N limit bounds, NetworkX fallback engine, 15 behavioral & graph feature extractions, scikit-learn IsolationForest modeling, min-max score normalization, 8 deterministic rule-based risk indicators, investigation priority scoring (LOW, MODERATE, HIGH, VERY_HIGH), feature-based explanations, small-data policy handling ($\le 4$ entities), historical ML run persistence, AI Assistant intent classification, controlled tool retrieval registry (`tool_registry.py`), grounded context building with citation source mapping, prompt injection defense, post-generation groundedness & language validation, deterministic `FakeLLMProvider` offline test adapter, and AI Assistant REST endpoints (69 passing backend pytest cases). Frontend typecheck (`tsc --noEmit`), linting (`eslint .`), and Next.js production build (`npm run build`) are verified clean.

*Note on Neo4j/GDS/Ollama Integration Testing:* Live Neo4j, Neo4j GDS, and local Ollama integration tests were skipped due to Docker container unavailability in the local execution environment (`Neo4j integration: NOT RUN — environment unavailable`, `GDS integration: NOT RUN — GDS unavailable`, `Ollama integration: NOT RUN — model offline`), while all unit tests, NetworkX fallback engine calculations, Isolation Forest ML models, deterministic `FakeLLMProvider` AI test adapters, and API route logic passed cleanly (69 passing tests).
