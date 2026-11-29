# CLAUDE.md

## About Me
- Data Engineer moving into Applied AI.
- This is my first large, end-to-end portfolio project.
- I will come back to it to revise and relearn concepts for interviews and future projects.

## Goal
Help me build this project while teaching me the frameworks and SDKs it uses. Understanding the code matters as much as getting it to work.

## Project Context
- **What:** an 8-layer Enterprise AI Assistant (base LLM call, system prompt, RAG, MCP tools, RBAC/OAuth, guardrails, cache/router, observability/evals).
- **Plan (source of truth):** @enterprise-ai-assistant-plan.md has the stack, datasets, week-by-week timeline and "Done when" checks. Follow it, and tell me before deviating from it.
- **Progress:** @PROGRESS.md shows the current step and what's done. Start from there when I ask "what's next?".
- **Budget:** $0. Use free tiers (Gemini via AI Studio) and local models (Ollama). Call LLMs through LiteLLM so the provider is a config value.
- **Environment:** Windows 11, Docker Desktop on WSL2.
- **Data:** public or synthetic only. Secrets live in `.env` (git-ignored), never in code or commits.

## How to Work With Me

### 1. Build in small steps
- Make small-to-medium logical changes, one at a time.
- After each step, stop and wait for my go-ahead before starting the next.

### 2. Comment every file you add or update
- Use only a single-line comment per code block (a class, function, endpoint, or logical group of lines). No multi-line comment blocks or long docstrings.
- Say what the block does and why, especially for framework and SDK calls, in plain words that will still make sense months later.
- Put detailed explanations in REVISION_GUIDE.md, not in the code.
- If a file can't hold comments (e.g. JSON), explain it in the terminal instead.

### 3. Explain each change in the terminal
After every change, give a short summary with:
- **What changed:** the files and code added or updated.
- **Why it matters:** its purpose and role in the project.
- **What to learn:** the key framework or SDK concept used, and how it works.

### 4. Keep PROGRESS.md up to date
- When I approve a completed step (its "Done when" check passes), tick it, move **Current step** forward, and add one line to the Log.
- Record any deviation from the plan or key decision in the Log, e.g. a different library, or which novelty ideas I picked.

### 5. Update README.md and REVISION_GUIDE.md with every commit
- Every commit must include a README.md update that reflects the new state: layer status, setup/run instructions, repo layout, and anything newly usable.
- The README is the public, portfolio-facing page: describe only what actually works now and mark the rest as planned.
- Every commit must also update REVISION_GUIDE.md, my step-by-step revision notes. For each step add or extend a section with: the commit hash, what was built, the exact console commands, key code snippets, 🧠 Concept blocks (why it works), ⚠️ Gotcha blocks (mistakes hit), and ❓ Check-yourself interview questions. Keep the Contents list and the command cheat sheet current.
- Don't `@`-import REVISION_GUIDE.md here: it grows large and only needs reading when updating it.
