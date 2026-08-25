# Contributing to InvestiGraph AI

Thank you for your interest in contributing to **InvestiGraph AI**! This guide outlines the development environment setup, code style standards, testing expectations, and pull request workflow.

---

## 1. Code of Conduct & Principles

InvestiGraph AI is built as an open-source, portfolio-grade digital evidence workbench.
All contributions must adhere to our core system rules:

1. **Non-Attribution Rule:** InvestiGraph AI **assists analysts; it never determines guilt or identity**.
2. **Read-Only AI Boundaries:** AI assistant features must strictly execute read-only database tools; AI components must never mutate database state.
3. **IDOR & RBAC Security:** Every backend route handling case data MUST enforce case scoping (`WHERE case_id = :case_id`) and role authorization.
4. **Deterministic Fallbacks:** Fallback mechanisms (NetworkX for Neo4j, FakeLLM for Ollama) must remain fully functional.

---

## 2. Development Setup

### Prerequisites
- **Python:** `3.12.x`
- **Node.js:** `22.x`
- **Package Manager:** `pnpm` (`^9.x` / `^11.x`)

### Setting Up Backend
```bash
cd backend
python -m venv .venv
# Activate .venv (Windows: .venv\Scripts\activate | Linux: source .venv/bin/activate)
python -m pip install -e ".[dev]"
alembic upgrade head
python -m app.cli.demo_data --reset
```

### Setting Up Frontend
```bash
cd frontend
pnpm install
pnpm dev
```

---

## 3. Pull Request Guidelines

Before submitting a pull request, ensure all verification commands pass cleanly:

```bash
# 1. Run Backend Pytest Test Suite
cd backend
python -m pytest

# 2. Run Frontend TypeScript Typecheck
cd frontend
pnpm typecheck

# 3. Run Frontend Production Build
cd frontend
pnpm build

# 4. Check Code Formatting Hygiene
git diff --check
```

### PR Requirements
- Write unit or integration tests for new services or endpoints.
- Do not commit `.env`, credentials, or temporary database files (`*.db`).
- Keep pull requests focused on one logical feature or fix.
- Follow existing formatting and naming conventions (`snake_case` for Python, `camelCase` for TypeScript).
