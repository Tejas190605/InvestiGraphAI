# InvestiGraph AI Contributor Guide

## Purpose

InvestiGraph AI is an educational, production-inspired digital evidence correlation platform. It transforms synthetic or legally usable public evidence into explainable investigation leads. It assists analysts; it never determines guilt or identity.

## Sources of truth

- `C:\Users\tejas\Downloads\InvestiGraph AI PROJ SPECIFICATION.docx` is the detailed project specification.
- `docs/` records decisions that are currently settled. It must not override the specification or an explicit user instruction.

## Architecture

- Frontend: Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, Cytoscape.js, Recharts.
- Backend: FastAPI, Pydantic, SQLAlchemy, Pandas, NetworkX, scikit-learn, Neo4j Python Driver.
- Data: PostgreSQL for application data; Neo4j for investigation relationships.
- AI: Ollama/local LLM with a safe non-LLM fallback.

## Conventions

- Use TypeScript strict mode and typed API contracts on the frontend.
- Keep frontend features cohesive; route code should compose feature components, not contain business logic.
- Keep FastAPI routes thin. Put business logic in services, persistence in repositories, graph logic in `app/graph`, ML in `app/ml`, and AI in `app/ai`.
- Use Pydantic request/response schemas and SQLAlchemy models. Prefer small focused modules.
- Use REST endpoints under `/api/v1` and structured API errors with a request ID.
- Add tests with every feature. Do not modify unrelated files or commit unless asked.

## Security and data rules

- Never commit `.env`, credentials, tokens, or generated secrets. Use environment variables only.
- Enforce authorization in the API; client-side checks are not sufficient.
- Validate uploads, parameterize database queries, restrict CORS, and avoid sensitive values in logs.
- AI may only run validated, parameterized, read-only approved graph queries. It must never write to a database.
- Use synthetic identifiers and synthetic/public data only. Do not access private accounts, bypass authentication, deanonymize people, or provide autonomous criminal attribution.
- Findings must retain evidence references, explanations, confidence, and uncertainty-aware language such as "Potential Match" and "Possible Association".

## Workflow

1. Read the relevant specification and existing code before editing.
2. Work one approved phase at a time; keep each change runnable.
3. Implement tests and documentation alongside the feature.
4. Run relevant validation and fix regressions before advancing.

## Planned commands

```powershell
pnpm install
pnpm lint
pnpm typecheck
pnpm build
python -m pytest
docker compose config
docker compose up --build
```

Use `npm.cmd` or `pnpm.cmd` in PowerShell if the execution policy blocks `.ps1` command shims.
