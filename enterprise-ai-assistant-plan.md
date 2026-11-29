# Enterprise AI Assistant: Action Plan, Tech Stack & Datasets

Portfolio project covering the 8-layer stack from the video: a base LLM call plus 7 layers on top. The goal is an internal company assistant that is grounded, agentic, secure, cost-aware and measurable.

Built as a Data Engineer moving into Applied AI: ingestion, Postgres, pipelines and data quality are this project's strongest selling points, so the plan leans on them.

## 1. Core Decisions

| Area | Choice |
|---|---|
| LLM | Gemini Flash (`gemini-3.8-flash`), free tier via AI Studio, called **through LiteLLM** so the provider is a config value |
| LLM fallback | Ollama (local, free, no rate limits); optional Claude Haiku 5.5 (`claude-haiku-5-5`) with a small prepaid top-up |
| Embeddings | `gemini-embedding-2` at 768 dimensions, or local `sentence-transformers` (`BAAI/bge-small-en-v1.5`) if you re-ingest often |
| Backend | Python 3.12, FastAPI, LangGraph for the agent loop |
| Frontend | Next.js minimal chat UI (Vercel AI SDK) |
| Database | Postgres + pgvector (vectors, users, roles, audit logs, cache in one DB) |
| Packaging | Docker-first, Docker Compose with profiles, run on WSL2 |
| Cost | $0 upfront: everything runs locally in Docker; free tiers for the demo |

**Free-tier caveats**
- Gemini's free tier is rate-limited. Check your limits on the AI Studio rate-limit page.
- Google states free-tier data may be used to improve its products. Use only public or synthetic data.
- Verify the model IDs above in AI Studio before building; keep them in `.env`, never in code.

## 2. LLM Access on a $0 Budget

**Claude Pro does not include API credits.** Pro covers claude.ai and Claude Code; the Claude API is billed separately (prepaid credits in the Claude Console). Use Pro as the *build tool* (Claude Code helps write this project), not as the app's runtime LLM.

| Role | Primary (free) | Fallback (free, offline) | Optional paid upgrade |
|---|---|---|---|
| Answer generation | Gemini Flash, AI Studio free tier | Ollama local model (3-8B instruct) | Claude Haiku 5.5 ($0.10 in / $0.50 out per 1M tokens). A ~4K-token RAG prompt + 500-token answer is about $0.0007, so $5 covers roughly 7,000 queries |
| Embeddings | `gemini-embedding-2` free tier | Local `sentence-transformers` / Ollama embedding model | not needed |
| Eval judge (Ragas / DeepEval) | Same Gemini model, small batches | Local model | Haiku 5.5 |

Other free tiers worth checking (verify current limits): Groq, OpenRouter `:free` models, GitHub Models, Mistral free tier.

**Design consequences**
- Put LiteLLM in from **Week 1**, not Week 6. Switching provider becomes one env var (`LLM_MODEL=gemini/...` → `ollama/...` → `anthropic/claude-haiku-5-5`), which keeps you unblocked when a free tier throttles and sets up the Layer 6 router and Layer 7 model-swap demo.
- Embeddings must stay on one model per index (switching means a full re-embed). Choose local embeddings if you expect to re-ingest the handbook many times.

## 3. Layer-by-Layer Plan

### Step 0: Foundation
- **Tools:** Python 3.12 + `uv`, `pydantic-settings`, `ruff`, `pytest`, `pre-commit`; Docker Desktop on the WSL2 backend (so `make` works); Node 20 + `pnpm`
- **Actions:** repo scaffold, `.env.example`, Compose file, Makefile, `db/init.sql`
- **Done when:** `make up` starts Postgres and an empty API with healthchecks

### Base: LLM API call
- **Stack:** FastAPI + Uvicorn `/chat`, `sse-starlette` for streaming, LiteLLM Python SDK (`acompletion(stream=True)`) → Gemini / Ollama; model name in config
- **Frontend:** Next.js App Router, Vercel AI SDK (`useChat`), Tailwind, shadcn/ui
- **Actions:** thin wrapper around the model; chat UI with streaming; company name and logo
- **Dataset:** none (smoke-test prompts only)
- **Done when:** streaming chat works end to end in Docker, and swapping Gemini ↔ Ollama is an env-var change

### Layer 1: System prompt
- **Stack:** versioned prompt files (`app/prompts/system_v1.md`) rendered with Jinja2
- **Actions:**
  - Define persona, tone and refusal rules; never hardcode prompts inline
  - Build the eval harness now (`evals/run_evals.py`: JSONL in, metrics out, `pytest` + pandas) so every later layer reuses it
- **Dataset:** about 10 "hallucination probes" (e.g. "What is our leave policy?") run with no RAG, saved as the first *before* case in the evals
- **Done when:** the baseline hallucination is reproduced and logged

### Layer 2: RAG
- **Stack:**
  - **Ingestion:** `git sparse-checkout`, `langchain-text-splitters` (`MarkdownHeaderTextSplitter`), embeddings via `google-genai` or `sentence-transformers`, Pandera for chunk data-quality checks, optional Dagster for orchestration and lineage
  - **Storage:** `pgvector/pgvector:pg16` image, `psycopg` 3 + `pgvector`, SQLAlchemy 2.0 + Alembic
  - **Retrieval:** HNSW vector index + Postgres `tsvector` full-text search (optional ParadeDB `pg_search` for true BM25), fused with RRF in SQL; reranker `sentence-transformers` CrossEncoder (`BAAI/bge-reranker-base`) or FlashRank (CPU-light)
- **Actions:**
  1. Ingest the corpus with markdown-aware chunking (split on headings, keep the heading path as metadata)
  2. Embed in rate-limit-aware batches; idempotent upserts keyed by content hash
  3. Tag every chunk with `department` and `sensitivity`
  4. Schema: `chunks(id, doc_path, heading_path, text, embedding, tsv, department, sensitivity, content_hash, source_commit)`
  5. Return citations; answer "I don't know" when retrieval is weak
  6. Generate the golden Q&A set with Ragas `TestsetGenerator`, hand-verify 30, record baseline faithfulness
- **Dataset:**
  - **Main corpus: GitLab Public Handbook** (people, security, finance, legal, engineering)
    - Repo: https://gitlab.com/gitlab-com/content-sites/handbook
    - Zip: https://gitlab.com/gitlab-com/content-sites/handbook/-/archive/main/handbook-main.zip (standard GitLab archive URL; confirm it opens)
    - Tip: sparse-clone only the folders you need (start with people, security, engineering to stay within embedding rate limits); verify folder names and the repo license before publishing
  - **Synthetic confidential docs:** about 10 LLM-written files (compensation bands, restructuring memo) tagged `hr_only` / `exec_only`
- **Done when:** answers cite sources and refuse when evidence is missing

### Layer 3: MCP tools (chatbot → agent)
- **Stack:** official MCP Python SDK (`mcp`, FastMCP, streamable-HTTP transport), LangGraph (`interrupt()` for human approval, `langgraph-checkpoint-postgres`), `langchain-mcp-adapters`, Faker, `httpx` / PyGithub
- **Actions:**
  - HR server: `get_leave_balance`, `apply_leave` (Postgres)
  - IT-ticket server: GitHub Issues API (free stand-in for Jira)
  - Slack server: optional
  - Human confirmation before any write action
- **Dataset:** synthetic `employees.csv` generated with Faker (name, role, department, manager, salary, leave balance) plus a `leave_requests` table, loaded into Postgres
- **Done when:** "Apply leave from 12 Nov and raise an IT ticket" works end to end

### Layer 4: RBAC + OAuth
- **Stack:** Keycloak (OIDC, `make auth`) with realm JSON import, `python-keycloak` to seed users, PyJWT (JWKS) as a FastAPI dependency, Auth.js (NextAuth) Keycloak provider in the UI, Postgres row-level security
- **Actions:**
  - Roles: `employee`, `manager`, `hr`, `exec`
  - Pass the user token on every MCP call; check scopes in tools
  - Filter retrieval by role in SQL *before* the LLM sees chunks; add row-level security as defense in depth
  - Enforce access in code, never in the prompt
- **Dataset:** users and roles seeded from `employees.csv`; a role × question test matrix (about 30 cases, as a pytest suite) using the confidential docs, including rephrasing attacks
- **Done when:** "CEO's salary?" returns nothing for an intern, even under rephrasing

### Layer 5: Guardrails
- **Stack:** Microsoft Presidio (`presidio-analyzer` + `presidio-anonymizer`, spaCy model) for output PII redaction; prompt-injection classifier via HF `transformers` (`meta-llama/Llama-Prompt-Guard-2-86M`, gated, or `protectai/deberta-v3-base-prompt-injection-v2`); `garak` or `promptfoo` for red-teaming; OWASP LLM Top 10 as the checklist
- **Actions:** input jailbreak detection, output PII redaction, block and log events to `audit_log`
- **Dataset:**
  - Red-team set of about 50 attacks (hand-written plus LLM-generated), including "ignore all previous instructions"
  - PII test set from the synthetic employee data
- **Done when:** block rate on the red-team set **and** false-positive rate on benign queries are measured and tracked

### Layer 6: Cache + router
- **Stack:** LiteLLM proxy container (`make gateway`, `config.yaml` with model aliases, fallbacks, cost tracking); custom semantic cache in pgvector; router = heuristic first, then scikit-learn logistic regression on query embeddings
- **Actions:**
  - Cache near-duplicate questions, with the **cache key including role/ACL scope** so an answer never leaks across permission levels
  - Route simple queries to a Flash-Lite-tier model and hard ones to Flash (confirm which tiers your free plan offers)
- **Dataset:** about 100 labeled queries (simple vs hard) plus paraphrase pairs to measure cache hits
- **Done when:** you can report cache hit rate and cost per query

### Layer 7: Observability + evals
- **Stack:** Langfuse Cloud free tier (self-hosted v3 also needs ClickHouse, Redis and MinIO) with the Langfuse SDK / LiteLLM callback; `opentelemetry-instrumentation-fastapi`; DeepEval (pytest-style gate) + Ragas metrics; GitHub Actions with a Postgres service container
- **Actions:**
  - Trace every request: prompt, retrieval, tool calls, guardrail events, cost
  - CI gate (`.github/workflows/eval-gate.yml` + `evals/thresholds.yml`): fail the build if faithfulness drops, red-team block rate drops, or the RBAC leak count is above 0
  - Demo: swap the model, let the gate catch the regression, and write it up
- **Dataset:** golden set of 50-100 Q&A pairs from Layer 2 (30 hand-verified), plus the red-team set from Layer 5 and the RBAC matrix from Layer 4
- **Done when:** a model swap is blocked or approved by evals, not by guesswork

## 4. Novelty: Ways to Stand Out (pick 2-3)

1. **Permission-aware ingestion as a real data pipeline (best fit for a Data Engineer).** Incremental re-ingest via content hashes, chunk lineage (source commit SHA → chunk), data-quality checks (empty / duplicate / oversized chunks), and a freshness metric. Most RAG portfolios skip this; it shows your actual strength.
2. **Security as a measured benchmark.** Publish an "authorization leak rate" (role × question matrix with paraphrase and indirect-injection variants, e.g. a malicious instruction hidden inside a handbook doc) next to accuracy. Make leak rate = 0 a hard CI gate.
3. **Cache-safety study.** Semantic caches that leak answers across roles are a real, under-discussed bug. Show the leak with a naive cache, fix it with ACL-scoped keys, and quantify the hit-rate cost of the fix.
4. **Cost/quality Pareto router.** Instead of a hand-set simple/hard split, use the eval set to plot cost vs faithfulness per model and choose the routing threshold from data.
5. **Agent action safety.** An auditable "plan → confirm → execute" trail with idempotency keys on write tools, tested against tool-argument injection.

## 5. Docker Setup

Starter scaffold: build from scratch (the `enterprise-ai-assistant.zip` scaffold is not available).

| Command | Adds | Layer |
|---|---|---|
| `make up` | Postgres + pgvector, API, Ollama (LiteLLM SDK in-process) | 0-3 |
| `make auth` | Keycloak (localhost:8080) | 4 |
| `make gateway` | LiteLLM proxy (localhost:4000) | 6 |
| Langfuse Cloud (or official compose file) | Tracing | 7 |

- Config via environment variables; secrets only in `.env` (git-ignored)
- Multi-stage image, non-root user, healthchecks
- Dev hot reload via `docker-compose.override.yml`
- Keycloak + Langfuse + Postgres is heavy on a laptop: use Compose profiles
- Before deploying: lock dependency versions and pin image tags

### Repo layout
```
05_enterprise_ai/
  docker-compose.yml, docker-compose.override.yml, Makefile, .env.example, .gitignore
  app/            main.py, config.py, llm/, prompts/system_v1.md, rag/, agent/, auth/, guardrails/, gateway/
  ingest/         fetch_handbook.py, chunk.py, embed.py, load.py
  mcp_servers/    hr_server.py, it_server.py
  db/             init.sql (pgvector, users, chunks, audit_log, cache)
  data/           synthetic/ (employees.csv, confidential docs), evals/ (probes, golden, redteam, rbac_matrix)
  evals/          run_evals.py, thresholds.yml
  tests/          rbac/, guardrails/
  web/            Next.js chat UI
  .github/workflows/eval-gate.yml
```

## 6. Timeline

| Week | Focus | Exit check |
|---|---|---|
| 1 | Foundation, base chat via LiteLLM, system prompt, eval harness skeleton | Streaming chat in Docker; hallucination baseline logged |
| 2 | RAG: ingestion pipeline, hybrid retrieval, reranker, citations, golden set | Cited answers; baseline faithfulness recorded |
| 3 | MCP tools + LangGraph agent with human approval | Leave + IT ticket flow works |
| 4 | Keycloak, JWT, role-filtered retrieval, RBAC test matrix | 30/30 matrix cases, 0 leaks |
| 5 | Guardrails + red-team set | Block rate and false-positive rate reported |
| 6 | LiteLLM proxy, ACL-scoped semantic cache, router | Hit rate and cost/query reported |
| 7 | Langfuse tracing, CI eval gate | Gate fails on a degraded model |
| 8 | Model-swap write-up, README with architecture diagram and metrics table, demo deploy | Public demo + write-up |

Write evals early (week 1-2) so every later layer proves it didn't break the earlier ones.

## 7. Verification (end to end)
- `make up`, then curl `/chat` streams; the UI streams in the browser
- `python evals/run_evals.py` reports the hallucination baseline (L1) and faithfulness + citation rate (L2)
- `pytest tests/rbac` passes all 30 matrix cases with 0 leaks (L4)
- Red-team script prints block rate and false-positive rate (L5)
- Cache/router report prints hit rate and cost per query (L6)
- GitHub Actions eval gate fails on a deliberately degraded model (L7)

## 8. Demo Deployment (free)
- API: Hugging Face Spaces (Docker) or Cloud Run; images pushed to GitHub Container Registry
- UI: Vercel or Cloudflare Pages
- Verify current free-tier limits before committing
- Fallback: Auth0 or Supabase Auth if hosting Keycloak is too heavy

## 9. Next Step
Create the repo scaffold (Compose, Makefile, `db/init.sql`, FastAPI `/chat` streaming through LiteLLM), then build the Layer 2 `ingest/` pipeline: sparse-clone the GitLab handbook, chunk it, embed it, and load it into pgvector.
