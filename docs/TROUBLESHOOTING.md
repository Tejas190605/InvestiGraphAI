# InvestiGraph AI — Troubleshooting & Diagnostics Guide

This document provides resolutions for common setup, database, port, and fallback issues encountered when running **InvestiGraph AI**.

---

## 1. Common Issues & Quick Fixes

### Issue A: Port 8000 or 3000 Already in Use
- **Symptom:** `error: [Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)`
- **Resolution:** Check running processes on port 8000 or 3000:
  - **PowerShell:** `Get-NetTCPConnection -LocalPort 8000,3000`
  - Terminate stale process or specify alternative port: `uvicorn app.main:app --port 8001`

### Issue B: PostgreSQL Database Connection Refused
- **Symptom:** `psycopg.OperationalError: cannot connect to server at "localhost"`
- **Resolution:** Verify PostgreSQL service status:
  - Ensure PostgreSQL 16 is running on port `5432`.
  - Verify credentials in `.env` match database user (`DATABASE_URL=postgresql+psycopg://investigraph:investigraph_dev@localhost:5432/investigraph`).

### Issue C: Neo4j Connection Warnings or NetworkX Fallback Banner
- **Symptom:** `Neo4j unavailable: using networkx-fallback engine.`
- **Explanation:** This is **expected and normal behavior** when Neo4j is not running locally. The platform automatically falls back to NetworkX for graph analytics without crashing.
- **To Enable Neo4j:** Start Neo4j container via `docker compose up -d neo4j` and verify credentials in `.env`.

### Issue D: Local Ollama / AI Assistant Offline
- **Symptom:** `Ollama connection refused; falling back to FakeLLMProvider.`
- **Explanation:** This is **expected and normal behavior** when local Ollama is not installed or running. The platform uses `FakeLLMProvider` to serve deterministic, grounded answers based on case evidence.
- **To Enable Ollama:** Run `docker compose --profile ai up -d ollama` or install Ollama locally (`ollama pull llama3.2`).

### Issue E: Next.js `.next` Lockfile Readlink Error (Windows)
- **Symptom:** `[Error: EINVAL: invalid argument, readlink ...] .next/server/middleware-build-manifest.js`
- **Resolution:** Remove stale `.next` build folder and rebuild:
  - **PowerShell:** `Remove-Item -Recurse -Force frontend\.next`
  - **Rebuild:** `cd frontend; pnpm build`

---

## 2. Infrastructure Diagnostics Endpoint

Navigate to `http://localhost:3000/status` or query `GET http://localhost:8000/health` to view real-time latency probes for PostgreSQL, Neo4j, GDS, and Ollama.
