# Security and Privacy

## Security baseline

- **IMPLEMENTED (Phase 1, 2, 3, 4, 5, 6, 7, 8 & 9):** Argon2id password hashing, JWT access tokens (15-min expiry), database-backed refresh tokens in HttpOnly cookies, refresh token revocation, backend RBAC (ADMIN, ANALYST, VIEWER), Case Membership access control & IDOR protection, Case Member management (`LEAD`, `INVESTIGATOR`, `VIEWER`), immutable archived case protections, Evidence Pipeline security (extension validation `.csv`/`.json`, 50 MB configurable upload limit, safe UUID storage filenames, path traversal protection, SHA-256 integrity calculation, duplicate evidence rejection `HTTP 409`, IDOR case authorization for evidence routes), Entity Resolution security (conservative over-merge prevention rules, case-scoped tenant isolation, object-level authorization across entity/candidate endpoints, read-only VIEWER candidate review restriction, deterministic feature-based match explanations, and complete evidence provenance links), Graph Engine security (100% parameterized Cypher queries, strict relationship type allowlist, strict node subtype allowlist, case-isolated graph partition, IDOR authorization check on graph endpoints, read-only VIEWER projection restriction, bounded neighborhood depth limits 1-3, bounded shortest-path depth limits 1-5, and dependency-unavailable fallback error responses when Neo4j is offline), Graph Analytics security (case-scoped tenant authorization on all analytics APIs, top-N limit bounds 1-100, safe time window bounds 1-168h, neutral non-incriminating analytical language, deterministic metric explanations, explicit engine transparency reporting `neo4j-gds` vs `networkx-fallback`, and stale graph warning indicators), ML & Anomaly Detection security (case-scoped tenant authorization on all anomaly endpoints, read-only VIEWER analysis execution restriction `HTTP 403`, fixed `random_state=42` reproducible IsolationForest execution, bounded hyperparameter selection `n_estimators` 100-500, small-data policy $\le 4$ entities returning `INSUFFICIENT_DATA`, feature-based deterministic explanations, strict non-incriminating analytical language *"Investigation Priority"*, and full ML run provenance metadata), AI Investigation Assistant security (case-scoped tenant authorization on all assistant endpoints, controlled retrieval tool registry `tool_registry.py` prohibiting raw Cypher/SQL, strict prompt injection defense treating retrieved evidence text as UNTRUSTED DATA, post-generation groundedness & language validator `validator.py`, zero raw LLM knowledge usage, explicit citation verification, and graceful `AI_UNAVAILABLE` fallback when local model is offline), generic authentication error messages, secret-safe configuration, `.env` exclusion, validated request IDs, structured public errors, and sanitized JSON logging.

### Phase 3 Case Authorization Matrix

| Global Role | Case Membership | Read Case | Create Case | Update / Archive Case | Manage Case Members |
| --- | --- | --- | --- | --- | --- |
| **ADMIN** | Any / None | Yes (Bypasses membership) | Yes | Yes | Yes |
| **ANALYST** | Creator or `LEAD` | Yes | Yes | Yes | Yes |
| **ANALYST** | `INVESTIGATOR` | Yes | Yes | Yes | No (`HTTP 403`) |
| **ANALYST** | `VIEWER` | Yes | Yes | No (`HTTP 403`) | No (`HTTP 403`) |
| **ANALYST** | Non-member | No (`HTTP 403`) | Yes | No (`HTTP 403`) | No (`HTTP 403`) |
| **VIEWER** | Creator or Member | Yes | No (`HTTP 403`) | No (`HTTP 403`) | No (`HTTP 403`) |
| **VIEWER** | Non-member | No (`HTTP 403`) | No (`HTTP 403`) | No (`HTTP 403`) | No (`HTTP 403`) |
- Frontend dependencies use the maintained Next.js 15.5 release line and are pinned to a security-patched version.
- Hash passwords using a current, vetted password-hashing library.
- Authenticate with expiring JWTs and enforce roles in backend dependencies.
- Validate all request data and uploaded files server-side.
- Use environment variables for `DATABASE_URL`, `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, `JWT_SECRET`, and `OLLAMA_BASE_URL`.
- Commit `.env.example`, never `.env` or credentials.
- Restrict CORS, set secure HTTP headers, rate-limit public/auth-sensitive endpoints, and use parameterized SQL/Cypher.
- Record auditable security and case actions without logging secrets or unnecessary evidence contents.

## AI controls

- No unrestricted database access or database writes.
- Ground explanations in returned evidence and label facts, inferences, possible associations, anomalies, and uncertainty distinctly.
- Never fabricate evidence, declare guilt, or claim certainty beyond evidence-supported confidence.
- Use a deterministic evidence-based fallback if Ollama is unavailable.

## Data and capability restrictions

Only synthetic or legally usable public datasets are in scope. Do not access private accounts, bypass authentication, conduct unauthorized surveillance, deanonymize real people, scrape private personal data, deploy malware, steal credentials, or make autonomous criminal-attribution decisions.

Demo identifiers must be fictional (for example, `P001`, `DEVICE-003`, and `WALLET-009`). Dataset provenance and applicable licenses must be documented.
