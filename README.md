# Enterprise AI Assistant

An internal company assistant built layer by layer: a base LLM call plus seven production layers on top. It is meant to be **grounded** (RAG with citations), **agentic** (MCP tools with human approval), **secure** (RBAC, guardrails), **cost-aware** (semantic cache, model router) and **measurable** (tracing, CI eval gates).

It's a portfolio project by a Data Engineer moving into Applied AI, so it leans on data engineering: an incremental ingestion pipeline, Postgres + pgvector, and data-quality checks.

> **Status:** 🚧 Early build, Step 0 (Foundation). A minimal FastAPI app with a `/health` endpoint runs locally. Docker and Postgres come next. See [PROGRESS.md](PROGRESS.md).

## The 8 layers

| # | Layer | What it adds | Status |
|---|---|---|---|
| 0 | Foundation | Repo scaffold, Docker Compose, Makefile, Postgres | 🚧 In progress |
| Base | LLM API call | FastAPI `/chat` streaming via LiteLLM, Next.js chat UI | ⬜ Planned |
| 1 | System prompt | Versioned prompts, eval harness, hallucination baseline | ⬜ Planned |
| 2 | RAG | GitLab Handbook ingestion, hybrid search (vector + full-text, RRF), reranker, citations | ⬜ Planned |
| 3 | MCP tools | HR and IT-ticket MCP servers, LangGraph agent with human approval | ⬜ Planned |
| 4 | RBAC + OAuth | Keycloak, JWT, role-filtered retrieval, Postgres row-level security | ⬜ Planned |
| 5 | Guardrails | Presidio PII redaction, prompt-injection classifier, red-team set | ⬜ Planned |
| 6 | Cache + router | LiteLLM proxy, ACL-scoped semantic cache, cost-aware router | ⬜ Planned |
| 7 | Observability + evals | Langfuse tracing, DeepEval/Ragas, GitHub Actions eval gate | ⬜ Planned |

## Tech stack

- **LLM:** Gemini Flash (AI Studio free tier) with Ollama as the local fallback, both called through **LiteLLM**, so the provider is just an env var
- **Backend:** Python 3.12, FastAPI, LangGraph
- **Data:** Postgres + pgvector (vectors, users, audit log and cache in one database)
- **Frontend:** Next.js + Vercel AI SDK
- **Tooling:** uv, ruff, pytest, Docker Compose (WSL2)
- **Budget:** $0 (free tiers and local models only; data is public or synthetic)

## Getting started

Prerequisites: [uv](https://docs.astral.sh/uv/) and Docker Desktop. Python 3.12 is installed automatically by uv.

```bash
git clone https://github.com/singhadityakumar1711/enterprise-ai.git
cd enterprise-ai
cp .env.example .env     # then fill in real values (never commit .env)
uv sync                  # creates .venv with Python 3.12 and all dependencies
```

### Run the API locally (no Docker yet)

```bash
uv run uvicorn app.main:app --reload       # serves http://localhost:8000
curl http://localhost:8000/health          # {"status":"ok","env":"dev","version":"0.1.0"}
```

Interactive API docs: http://localhost:8000/docs

### Checks

```bash
uv run ruff check . && uv run ruff format --check .   # lint + formatting
uv run pytest                                          # tests
```

Running everything in Docker (`make up`: API + Postgres with healthchecks) arrives at the end of Step 0.

## Repo layout (current)

```
.claude/skills/frontend-design/ # Claude Code skill for the chat UI's visual design (see below)
app/
  config.py                     # typed settings from env vars / .env (pydantic-settings)
  main.py                       # FastAPI app: /health (and /chat from the Base step)
tests/
  conftest.py                   # shared fixtures: isolate tests from env vars / cached settings
  test_health.py                # /health + settings tests (pytest, TestClient)
.env.example                    # template for all settings (copy to .env)
.gitattributes                  # forces LF line endings (Docker-safe on Windows)
pyproject.toml / uv.lock        # Python dependencies (uv)
.python-version                 # pins Python 3.12
REVISION_GUIDE.md               # step-by-step build notes for revision (updated every commit)
enterprise-ai-assistant-plan.md # full plan: stack, datasets, timeline, "Done when" checks
PROGRESS.md                     # current step, checklist, decision log
```

The full target layout is in the [plan](enterprise-ai-assistant-plan.md#repo-layout).

## Built with Claude Code

This project is built with [Claude Code](https://claude.com/claude-code) as a pair programmer. Project instructions are in [CLAUDE.md](CLAUDE.md). Project-scoped skills live in `.claude/skills/` and load automatically for anyone who opens the repo in Claude Code:

| Skill | Source | Used for |
|---|---|---|
| `frontend-design` | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/frontend-design) @ `e4bb5d9`, unmodified, Apache-2.0 | A distinctive, accessible Next.js chat UI (Base step) |

## Docs

- [Action plan](enterprise-ai-assistant-plan.md): architecture, stack, datasets and week-by-week timeline
- [Progress](PROGRESS.md): what's done and the decisions taken
- [Revision guide](REVISION_GUIDE.md): step-by-step build notes with commands, code, concepts and interview questions
