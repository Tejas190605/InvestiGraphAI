# Database Design

## Status

**IMPLEMENTED (Phase 1, 2, 3, 4, 5, 6, 7, 8 & 9):** shared SQLAlchemy declarative base, PostgreSQL-compatible session infrastructure, Alembic migrations (`0001_authentication_schema.py`, `0002_cases_schema.py`, `0003_evidence_schema.py`, `0004_entity_resolution_schema.py`, `0005_ml_anomaly_schema.py`, `0006_ai_assistant_schema.py`), authentication tables, case management tables, evidence tables, entity resolution tables, ML anomaly detection tables (`ml_runs`, `anomaly_scores`), AI Assistant tables (`assistant_conversations`, `assistant_messages`), and Neo4j Graph Projection layer (`Entity`, `Evidence` nodes, dynamic subtype labels, evidence-backed relationships with full provenance properties).

**PLANNED:** Findings, reports, and audit logs will be implemented in subsequent phases.

## PostgreSQL: application data

| Table | Purpose |
| --- | --- |
| `users`, `roles`, `user_roles` | Authentication and role assignment |
| `cases`, `case_members` | Investigation records and access membership |
| `evidence`, `evidence_records` | Evidence metadata, SHA-256 integrity, processing state, normalized records |
| `entities`, `entity_identifiers`, `entity_aliases` | Canonical entities, normalized identifiers, known aliases, and evidence provenance links |
| `entity_candidates` | Potential match candidates, match types, explainable score breakdown, and review workflow |
| `ml_runs`, `anomaly_scores` | ML run metadata (model version, parameters, feature names) and explainable entity anomaly scores, investigation priorities, feature snapshots, and risk indicators |
| `assistant_conversations`, `assistant_messages` | AI Assistant case-scoped conversation sessions, intent metadata, grounded answer text, and source citations JSON |
| `investigation_notes` | Analyst notes and edit audit trail |
| `findings` | Explainable, evidence-linked analysis results |
| `reports` | Report generation metadata and artifact reference |
| `audit_logs` | Security-relevant actions |

Case states are `NEW`, `ACTIVE`, `UNDER_REVIEW`, `COMPLETED`, and `ARCHIVED`. Priorities are `LOW`, `MEDIUM`, `HIGH`, and `CRITICAL`. Evidence processing states are `UPLOADED`, `VALIDATING`, `PROCESSING`, `PROCESSED`, and `FAILED`.

## Canonical evidence record

`EvidenceRecord` preserves: `id`, `case_id`, `source`, `source_type`, `timestamp`, `entity`, `entity_type`, `target`, `target_type`, `relationship`, `confidence`, and `metadata`.

## Neo4j: relationship intelligence (Phase 6 Implemented)

- **Node Labels:** Core labels `Entity` and `Evidence`. Dynamic entity subtype labels applied: `Person`, `Phone`, `Email`, `Device`, `IP`, `SocialAccount`, `Wallet`, `Location`, `Organization`, `Account`.
- **Node Constraints:** Uniqueness constraints on `(e:Entity {entity_id, case_id})` and `(ev:Evidence {evidence_id, case_id})`.
- **Relationship Types:** `CONNECTED_TO`, `LOGGED_FROM`, `TRANSFERRED_TO`, `INTERACTED_WITH`, `LOCATED_AT`, `ASSOCIATED_WITH`, `SUPPORTED_BY`, `OWNS`, `USES`.
- **Provenance Properties:** Every relationship retains `case_id`, `evidence_id`, `evidence_record_id`, `source` (filename), `source_row`, `source_record_id`, `timestamp`, `confidence`. `SUPPORTED_BY` links Entity nodes to Evidence file nodes.

## Security rules

- Tenant/case scope and authorization are enforced before accessing either store.
- Use parameterized SQL and parameterized Cypher only.
- Graph write operations originate only from backend processing services.
- AI-generated graph queries are allowlisted, read-only, parameterized, and validated before execution.
