# API Design

## Status

**IMPLEMENTED (Phase 1, 2, 3, 4, 5, 6, 7, 8 & 9):** `GET /health`, `GET /api/v1/health`, `GET /api/v1/ready`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me`, `/auth/test/*`, Case Management (`GET/POST /cases`, `GET/PATCH/DELETE /cases/{case_id}`, `/cases/{case_id}/members`), Evidence Pipeline (`POST/GET /cases/{case_id}/evidence`, `GET/DELETE /evidence/{evidence_id}`, `/evidence/{evidence_id}/records`), Entity Resolution (`POST /cases/{case_id}/entity-resolution/run`, `GET /cases/{case_id}/entities`, `/entities/stats`, `/entity-candidates`), Graph Engine (`POST /cases/{case_id}/graph/project`, `GET /cases/{case_id}/graph`, `/neighborhood/{entity_id}`, `/path`, `/stats`), Graph Analytics (`GET /cases/{case_id}/analytics/overview`, `/pagerank`, `/centrality`, `/communities`, `/transactions`, `/timeline`, `/entities/{entity_id}`), ML & Anomaly Detection (`POST /cases/{case_id}/anomalies/run`, `GET /cases/{case_id}/anomalies/runs`, `GET /cases/{case_id}/anomalies/latest`, `GET /cases/{case_id}/anomalies`, `GET /cases/{case_id}/anomalies/summary`, `GET /cases/{case_id}/anomalies/{entity_id}`), and AI Investigation Assistant (`POST /cases/{case_id}/assistant/chat`, `GET /cases/{case_id}/assistant/conversations`, `GET/DELETE /cases/{case_id}/assistant/conversations/{conversation_id}`).

**PLANNED:** PDF reporting routes.

## Route groups

| Group | Routes | Status |
| --- | --- | --- |
| Authentication | `POST /auth/login`, `POST /auth/logout`, `POST /auth/refresh`, `GET /auth/me`, `GET /auth/test/{viewer,analyst,admin}` | Implemented |
| Cases | `GET /cases`, `POST /cases`, `GET /cases/{case_id}`, `PATCH /cases/{case_id}`, `DELETE /cases/{case_id}`, `GET/POST /cases/{case_id}/members`, `PATCH/DELETE /cases/{case_id}/members/{user_id}` | Implemented |
| Evidence | `POST/GET /cases/{case_id}/evidence`, `GET/DELETE /evidence/{evidence_id}`, `GET /evidence/{evidence_id}/records` | Implemented |
| Entity Resolution | `POST /cases/{case_id}/entity-resolution/run`, `GET /cases/{case_id}/entities`, `GET /cases/{case_id}/entities/stats`, `GET /cases/{case_id}/entities/{entity_id}`, `GET /cases/{case_id}/entity-candidates`, `GET/PATCH /entity-candidates/{candidate_id}`, `POST /cases/{case_id}/entities/{entity_id}/merge` | Implemented |
| Graph | `POST /cases/{case_id}/graph/project`, `GET /cases/{case_id}/graph`, `GET /cases/{case_id}/graph/entities/{entity_id}`, `GET /cases/{case_id}/graph/neighborhood/{entity_id}`, `GET /cases/{case_id}/graph/path`, `GET /cases/{case_id}/graph/stats` | Implemented |
| Graph Analytics | `GET /cases/{case_id}/analytics/overview`, `GET /cases/{case_id}/analytics/pagerank`, `GET /cases/{case_id}/analytics/centrality`, `GET /cases/{case_id}/analytics/communities`, `GET /cases/{case_id}/analytics/transactions`, `GET /cases/{case_id}/analytics/timeline`, `GET /cases/{case_id}/analytics/entities/{entity_id}` | Implemented |
| Anomaly Detection | `POST /cases/{case_id}/anomalies/run`, `GET /cases/{case_id}/anomalies/runs`, `GET /cases/{case_id}/anomalies/latest`, `GET /cases/{case_id}/anomalies`, `GET /cases/{case_id}/anomalies/summary`, `GET /cases/{case_id}/anomalies/{entity_id}` | Implemented |
| AI Assistant | `POST /cases/{case_id}/assistant/chat`, `GET /cases/{case_id}/assistant/conversations`, `GET /cases/{case_id}/assistant/conversations/{conversation_id}`, `DELETE /cases/{case_id}/assistant/conversations/{conversation_id}` | Implemented |
| Analysis | `POST /cases/{case_id}/analysis`, `GET /cases/{case_id}/findings`, `GET /findings/{finding_id}` |
| Timeline | `GET /cases/{case_id}/timeline` |
| AI | `POST /cases/{case_id}/assistant/query`, `/explain`, `/summarize` |
| Reports | `POST /cases/{case_id}/reports`, `GET /reports/{report_id}`, `GET /reports/{report_id}/download` |

## Error contract

Errors use a stable public message and request ID. Internal exception details, secrets, and evidence contents must not be exposed.

```json
{
  "error": {
    "code": "INVALID_EVIDENCE",
    "message": "Required column 'timestamp' is missing",
    "request_id": "req_12345"
  }
}
```

## Safety boundary

`POST /graph/query` is not a general Cypher execution endpoint. It will accept only validated, parameterized, read-only operations approved by the backend. AI requests use the same restriction.
