# Progress

Tracks where the build is. Steps and "Done when" checks come from `enterprise-ai-assistant-plan.md`.

**Current step:** Step 0: Foundation (not started)

## Checklist
- [ ] Step 0: Foundation (repo scaffold, Compose, Makefile, `db/init.sql`, `.env.example`)
- [ ] Base: LLM API call (FastAPI `/chat` streaming via LiteLLM, Next.js chat UI)
- [ ] Layer 1: System prompt + eval harness + hallucination baseline
- [ ] Layer 2: RAG (ingestion pipeline, hybrid retrieval, reranker, citations, golden set)
- [ ] Layer 3: MCP tools + LangGraph agent with human approval
- [ ] Layer 4: RBAC + OAuth (Keycloak, JWT, role-filtered retrieval, RBAC test matrix)
- [ ] Layer 5: Guardrails (Presidio, prompt-injection classifier, red-team set)
- [ ] Layer 6: Cache + router (LiteLLM proxy, ACL-scoped semantic cache)
- [ ] Layer 7: Observability + evals (Langfuse, CI eval gate)
- [ ] Demo: model-swap write-up, README, free-tier deploy

## Novelty picks
Not chosen yet (see plan section 4; pick 2-3).

## Log
- 2026-11-29: Decision: project is its own git repo (`05_enterprise_ai/`), remote `github.com/singhadityakumar1711/enterprise-ai`, branch `main`. The parent `AI Roadmap` repo ignores `sample-projects/`.
<!-- One line per completed step: date, step, key decision or deviation from the plan. -->
