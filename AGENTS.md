# AGENTS.md

Instructions for AI coding agents (Claude Code, Cursor, Codex, Antigravity, GitHub Copilot) and automated contributors working in **AgentBench** (`PicadoLabs/agent-bench`).

## 1. Repository Architecture

- **`backend/app/`** — Core Python 3.10+ benchmarking engine, FastAPI server, CLI (`app/cli/main.py`), providers (`app/providers/`), sandboxes (`app/sandbox/`), scoring (`app/scoring/`), failure analysis (`app/failure_analysis/`), and SQLAlchemy storage (`app/storage/`).
- **`backend/tests/`** — `pytest` unit, integration, and E2E test suites.
- **`frontend/`** — React + TypeScript + Vite + Tailwind CSS web dashboard (`src/pages/`, `src/components/`, `src/lib/`).
- **`benchmarks/`** — Benchmark task definitions (`benchmarks/tasks/`) and target repositories (`benchmarks/repos/`).
- **`agentbench.py`** — Root CLI entrypoint wrapping `app.cli.main:main`.

## 2. Standard Verification Commands

Run these before opening or updating any pull request:

```bash
# Backend test suite
pytest backend/tests

# Backend linter
ruff check backend/ agentbench.py

# Frontend TypeScript check & production build
npm run build --prefix frontend

# CLI health check
python agentbench.py doctor
```

## 3. Coding Conventions

- **Python:** Target Python 3.10+. Use timezone-aware UTC timestamps (`datetime.now(timezone.utc)`), never `datetime.datetime.utcnow()`. Follow `ruff` formatting (`line-length = 100` in `pyproject.toml`).
- **TypeScript / React:** Strict TypeScript (`tsc && vite build` must pass with 0 errors). Use idiomatic React props (e.g., `onClick` handlers) instead of imperative `document.getElementById` DOM queries in `useEffect`.
- **Scope:** Keep PRs focused on the linked issue (`Closes #<id>`). Do not include unrelated refactors or formatting churn.

## 4. Security & Sandbox Boundaries (Non-Negotiable)

- **Never commit secrets:** Do not commit `.env`, API keys, or tokens. Document new environment variables in `.env.example` only.
- **Preserve sandbox isolation:**
  - `backend/app/sandbox/docker_sandbox.py` enforces workspace path-traversal checks (`PermissionError` on escape attempts) and configurable `mem_limit` / `nano_cpus` quotas.
  - `backend/app/sandbox/local_sandbox.py` strips sensitive host API keys case-insensitively (`k.upper() in sensitive_keys`) for cross-platform/Windows safety.
  - Never weaken or bypass these guards.
