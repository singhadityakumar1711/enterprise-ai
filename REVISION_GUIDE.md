# Revision Guide: Building the Enterprise AI Assistant

A step-by-step record of how this project was built: the exact commands, the key code, the concepts behind them and the gotchas hit along the way. Use it to rebuild the project from scratch, revise before interviews, or reuse a pattern in another project.

**How to use it**
- Sections follow the build order. Each one says which commit it shipped in, so you can run `git show <hash>` to see the full diff. A commit can't contain its own hash (the hash is computed from the content), so the newest section shows the commit subject and the next commit fills in the hash.
- 🧠 **Concept** blocks explain *why*. ⚠️ **Gotcha** blocks record mistakes worth remembering. ❓ **Check yourself** questions are for interview practice; try answering before you reread.
- Commands are for **Git Bash on Windows**, run from the project root, unless a block says otherwise.
- This file is updated with every commit (see the rule in `CLAUDE.md`).

## Contents

- [Part 0: Foundation](#part-0-foundation)
  - [0.1 Python project with uv](#01-python-project-with-uv)
  - [0.2 Git repo and GitHub remote](#02-git-repo-and-github-remote)
  - [0.3 Project-scoped Claude Code skill](#03-project-scoped-claude-code-skill)
  - [0.4 Settings, FastAPI `/health` and tests](#04-settings-fastapi-health-and-tests)
  - 0.5 Dockerfile *(next)*
  - 0.6 Docker Compose + Postgres *(planned)*
  - 0.7 Makefile and `make up` *(planned)*
- [Command cheat sheet](#command-cheat-sheet)

---

## Part 0: Foundation

**Goal (from the plan):** `make up` starts Postgres and an empty API, both with healthchecks.

### 0.1 Python project with uv

*Commit `92c1037`*

**What we built:** `.gitignore`, `.env.example`, `pyproject.toml`, `.python-version`, `uv.lock`.

**Commands**
```bash
uv --version                 # check uv is installed (0.8+)
echo "3.12" > .python-version  # pin the Python version for this project
uv sync                      # downloads Python 3.12 if needed, creates .venv, installs deps, writes uv.lock
uv run python --version      # run a command inside .venv without activating it -> Python 3.12.x
uv run ruff --version
```
Day-to-day dependency changes:
```bash
uv add fastapi               # add a runtime dependency (updates pyproject.toml + uv.lock)
uv add --dev pytest          # add a dev-only dependency (goes into [dependency-groups].dev)
uv remove <pkg>
```

**Key code: `pyproject.toml`**
```toml
[project]
name = "enterprise-ai-assistant"
requires-python = ">=3.12,<3.13"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.32",
    "pydantic-settings>=2.6",
]

[dependency-groups]          # PEP 735: dev tools, kept out of the production image
dev = ["ruff>=0.8", "pytest>=8.3", "httpx2>=2.16.2"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]           # lets tests `import app...`
```
There's no `[build-system]` table. This is an *application*, not a library, so uv only installs dependencies and doesn't package the project itself.

**Key code: `.env.example`** (committed) vs `.env` (git-ignored)
```bash
POSTGRES_HOST=db             # the Compose service name, not localhost (inside Docker)
LLM_MODEL=gemini/gemini-3.8-flash   # LiteLLM routes by prefix: gemini/... ollama/...
GEMINI_API_KEY=
```

> 🧠 **Concept: `pyproject.toml` vs `uv.lock`.** `pyproject.toml` lists the version *ranges* you allow (`fastapi>=0.115`). `uv.lock` records the *exact* versions and hashes that were resolved. Committing the lock file means your laptop, Docker and CI all install the same versions. It's the same idea as `package-lock.json` in Node.

> 🧠 **Concept: config through env vars (12-factor).** Code reads settings from the environment. `.env.example` documents what's needed, and `.env` holds the real secrets locally. Docker, CI and pydantic-settings all read env vars, so one mechanism works everywhere.

> ⚠️ **Gotcha: comments at the end of a line.** In `.gitignore`, `.venv/   # comment` is read as one literal pattern, so `.venv/` is *not* ignored. Many `.env` parsers have the same problem. Always put comments on their own line.

Verify ignore rules:
```bash
git check-ignore -v .env .venv/x     # prints the rule that matches each path, if any
```

❓ **Check yourself**
1. Why commit `uv.lock` but never `.env`?
2. What does `uv run` save you compared with activating a virtualenv?
3. Why is `POSTGRES_HOST=db` and not `localhost`?

---

### 0.2 Git repo and GitHub remote

*Commits `92c1037`, `d0493bd`*

**Situation:** the parent folder `D:\AI Roadmap` is already a git repo, and its `.gitignore` ignores `sample-projects/`. The project needed its own repo, joined to a GitHub repo that already had one commit (a README).

**Commands**
```bash
git ls-remote https://github.com/singhadityakumar1711/enterprise-ai.git   # does the remote exist? which branches?
git init -b main                                  # new repo, default branch "main"
git remote add origin https://github.com/singhadityakumar1711/enterprise-ai.git
git fetch origin                                  # download the remote's history (no file changes)
git reset origin/main                             # point local main at the remote's commit; keep my files
git checkout -- README.md                         # restore the remote's README into the working folder
git branch -u origin/main                         # local main tracks origin/main
git add -A && git commit -m "..."                 # first project commit
git push -u origin main                           # push; -u sets upstream so plain `git push` works later
```

> 🧠 **Concept: nested repos.** Git uses the nearest `.git` folder above the current directory. Inside `05_enterprise_ai/` that's the project repo, and the parent can't see it because it ignores `sample-projects/`.

> 🧠 **Concept: joining an existing remote.** If you `git init`, commit and push to a remote that already has commits, the push is rejected: the two histories share no common commit. Running `fetch` and then `reset origin/main` makes your first commit build on top of the remote's history.

> ⚠️ **Gotcha: CRLF warnings on Windows.** `core.autocrlf=true` checks files out with CRLF. In Linux containers, CRLF shell scripts fail with `/bin/sh^M: bad interpreter`. The fix is `.gitattributes` (section 0.4).

**Project rule:** every commit also updates `README.md` (a public status page) and this guide.

❓ **Check yourself**
1. What's the difference between `git reset origin/main` and `git reset --hard origin/main`?
2. Why does a push fail with "unrelated histories", and how do you avoid it?

---

### 0.3 Project-scoped Claude Code skill

*Commit `2efbe94`*

**What we built:** `.claude/skills/frontend-design/` (`SKILL.md` + `LICENSE.txt`), copied unmodified from `anthropics/skills` at commit `e4bb5d9`. It will guide the visual design of the Next.js chat UI in the Base step.

**Commands: download one folder of a large repo (sparse checkout)**
```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/anthropics/skills.git /tmp/anthropic-skills
cd /tmp/anthropic-skills
git sparse-checkout set skills/frontend-design   # only this folder gets checked out
git rev-parse --short HEAD                       # record the commit you installed (provenance)
# read SKILL.md before installing, because it becomes instructions the agent follows
mkdir -p <project>/.claude/skills && cp -r skills/frontend-design <project>/.claude/skills/
diff -r skills/frontend-design <project>/.claude/skills/frontend-design   # confirm identical
```
The alternative one-liner is `npx skills add anthropics/skills --skill frontend-design`. We avoided it so that every file was reviewed and no third-party npm code ran.

> 🧠 **Concept: skills.** A skill is a folder with a `SKILL.md`: a short header (`name`, `description`) plus instructions. At startup Claude Code reads only the header, and it loads the full text when a task matches the description. Scope: `~/.claude/skills/` applies to all projects, and `<repo>/.claude/skills/` applies to this repo only and is versioned with it.

> 🧠 **Concept: what a Claude Code session loads automatically.**
> - **In full:** every `CLAUDE.md` from the working folder up to the root, and any files it imports with `@file` (here, the plan and `PROGRESS.md`); also a git status snapshot.
> - **Header only:** skills.
> - **Not loaded:** README, code and this guide. Those are read on demand, so keep `CLAUDE.md` and its imports lean.

> ⚠️ **Gotcha: personal settings.** `.claude/settings.local.json` holds your personal permissions. Git-ignore it, but commit `.claude/skills/`.

❓ **Check yourself**
1. Why pin the source commit of a third-party skill?
2. Why doesn't installing many skills use up the model's context?

---

### 0.4 Settings, FastAPI `/health` and tests

*Commit: "Step 0 (piece 2): settings, /health, tests, revision guide" (hash added in the next commit)*

**What we built:** `.gitattributes`, `.env` (local only), `app/config.py`, `app/main.py`, `tests/conftest.py`, `tests/test_health.py`. A `/simplify` review (4 parallel agents: reuse, simplification, efficiency, altitude) then narrowed the ruff exclude, isolated tests from env vars, made `/health` async and typed `log_level`.

**Commands**
```bash
# Line endings: add .gitattributes, then re-apply the rules to already-tracked files
git add --renormalize .

# Create .env with a random DB password
cp .env.example .env
PW=$(uv run python -c "import secrets; print(secrets.token_urlsafe(24))")
sed -i "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$PW/" .env

# Quality checks
uv run ruff check .              # lint
uv run ruff format --check .     # formatting (drop --check to auto-format)
uv run pytest -q                 # tests

# Run the real server and call it
uv run uvicorn app.main:app --reload        # "module path : variable name"
curl http://localhost:8000/health           # {"status":"ok","env":"dev","version":"0.1.0"}
# browser: http://localhost:8000/docs       # auto-generated Swagger UI
```

**Key code: `.gitattributes`**
```gitattributes
* text=auto eol=lf     # all text files use LF, overriding each machine's autocrlf
*.ps1 text eol=crlf    # Windows scripts genuinely need CRLF
*.png binary
```

**Key code: `app/config.py` (pydantic-settings)**
```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["dev", "prod"] = "dev"   # only these values are accepted
    postgres_password: SecretStr              # no default -> app won't start without it
    postgres_host: str = "db"
    postgres_port: int = 5432                 # "abc" in env -> validation error at startup

    @property                                 # NOT @computed_field (see gotcha)
    def database_url(self) -> str:
        pw = self.postgres_password.get_secret_value()
        return f"postgresql+psycopg://{self.postgres_user}:{pw}@{self.postgres_host}:..."

@lru_cache                                    # read and validate .env once (singleton)
def get_settings() -> Settings:
    return Settings()
```

**Key code: `app/main.py` (FastAPI + dependency injection)**
```python
app = FastAPI(title="Enterprise AI Assistant", version="0.1.0")
SettingsDep = Annotated[Settings, Depends(get_settings)]

class HealthResponse(BaseModel):
    status: Literal["ok"]
    env: str
    version: str

@app.get("/health", tags=["ops"])
async def health(settings: SettingsDep) -> HealthResponse:   # FastAPI calls get_settings() for us
    return HealthResponse(status="ok", env=settings.app_env, version=app.version)
```

**Key code: `tests/test_health.py` (overriding dependencies)**
```python
def fake_settings() -> Settings:
    return Settings(_env_file=None, postgres_password="test-pw")   # ignore the real .env

@pytest.fixture
def client():
    app.dependency_overrides[get_settings] = fake_settings   # swap the dependency
    yield TestClient(app)                                    # in-process, no network
    app.dependency_overrides.clear()

def test_settings_build_database_url_and_hide_password():
    assert "test-pw" not in repr(fake_settings())
```

**Key code: `tests/conftest.py` (isolating tests from the shell and CI environment)**
```python
@pytest.fixture(autouse=True)                 # runs around every test automatically
def isolated_settings(monkeypatch):
    for name in Settings.model_fields:        # e.g. postgres_host -> POSTGRES_HOST
        monkeypatch.delenv(name.upper(), raising=False)   # restored after the test
    get_settings.cache_clear()                # no cached Settings leaking between tests
    yield
    get_settings.cache_clear()
```

> 🧠 **Concept: two sources of config leak into tests.** `_env_file=None` blocks the `.env` *file*, but real environment variables still win over defaults. In CI (Layer 7) `POSTGRES_HOST=localhost` would break an assertion expecting `@db:5432`. `monkeypatch.delenv` removes them for one test and restores them afterwards. `conftest.py` is pytest's auto-loaded home for shared fixtures.

> 🧠 **Concept: `async def` vs `def` in FastAPI.** FastAPI runs sync `def` endpoints and dependencies in a threadpool, so they can't block the event loop. That costs a thread hop and takes one of a limited number of thread slots. Use `async def` when a handler does no blocking I/O (like `/health`), and keep `def` for code that really blocks, such as sync DB drivers or CPU-heavy models. Never call blocking code inside an `async def`: it freezes every other request.

> 🧠 **Concept: pydantic-settings precedence.** Real env vars beat `.env`, which beats the class defaults. The same code works locally (reading `.env`), in Docker (env vars from Compose) and in CI (env vars from secrets).

> 🧠 **Concept: FastAPI `Depends`.** An endpoint declares what it needs, and FastAPI builds and passes it in. Tests replace any dependency through `app.dependency_overrides`, with no monkeypatching. Layer 4 will use the same pattern to inject the current user from a JWT.

> 🧠 **Concept: liveness vs readiness.** `/health` only answers "is the process up and is config loaded?" (liveness). A readiness check ("can I reach Postgres?") comes once the app actually uses the database.

> ⚠️ **Gotcha: `@computed_field` leaks secrets.** Pydantic includes computed fields in `repr()` and `model_dump()`. A `database_url` computed field printed the raw password into logs and tracebacks, even though `postgres_password` was a `SecretStr`. A test caught it, and the fix was a plain `@property`. Lesson: test that secrets don't leak. **Follow-up for Layer 2:** the property still *returns* a plain string containing the password, so `logger.info(settings.database_url)` would leak it. When SQLAlchemy arrives, return `sqlalchemy.URL.create(...)` instead, which masks the password in `str()`/`repr()` and is accepted by `create_engine`.

> ⚠️ **Gotcha: ruff formats Markdown too.** Recent ruff versions also format Python code blocks inside `.md` files, so `ruff format --check .` failed on this guide's shortened snippets. The linter never reads Markdown, so the fix is a **format-only exclude for this one file**: `[tool.ruff.format] exclude = ["REVISION_GUIDE.md"]`. A first attempt, `[tool.ruff] extend-exclude = ["*.md"]`, worked but was too broad: it would silently stop format checks on every future Markdown file with real code. Fix at the narrowest scope that covers the cause.

> ⚠️ **Gotcha: the `httpx` → `httpx2` deprecation warning.** Starlette 1.10 warns that `TestClient` with `httpx` is deprecated and says to install `httpx2`. Never install a package just because a warning or blog names it, because typosquatted lookalike packages are a real supply-chain attack. We checked it first:
> ```bash
> # 1. Does the framework itself declare it? (package metadata, not just a message)
> grep -i "Requires-Dist.*httpx" .venv/Lib/site-packages/starlette-*.dist-info/METADATA
> #    -> Requires-Dist: httpx2>=2.0.0; extra == 'full'
> # 2. Who publishes it? (PyPI JSON API)
> curl -s https://pypi.org/pypi/httpx2/json | python -c "import json,sys; i=json.load(sys.stdin)['info']; print(i['author_email'], i['maintainer_email'], i['project_urls'])"
> #    -> Tom Christie (creator of httpx + Starlette), Pydantic Services, github.com/pydantic/httpx2
> ```
> Then we swapped it: `uv remove --dev httpx && uv add --dev httpx2`, and the warning went away. Also check `pyproject.toml` afterwards: `uv remove` left the inline comments attached to the wrong lines.

❓ **Check yourself**
1. Why does `get_settings` use `@lru_cache`, and why does that make tests need `dependency_overrides`?
2. What does `SecretStr` protect against, and what doesn't it protect against?
3. Why pass `_env_file=None` in tests, and why isn't it enough on its own?
4. What's the difference between `uvicorn app.main:app` and `python app/main.py`?
5. When should a FastAPI endpoint be `async def`, and when plain `def`?

---

## Command cheat sheet

| Task | Command |
|---|---|
| Install / sync deps | `uv sync` |
| Add a dependency (runtime / dev) | `uv add <pkg>` / `uv add --dev <pkg>` |
| Run a tool in the venv | `uv run <cmd>` |
| Lint / format | `uv run ruff check .` / `uv run ruff format .` |
| Tests | `uv run pytest -q` |
| Run the API locally | `uv run uvicorn app.main:app --reload` |
| Health check | `curl http://localhost:8000/health` |
| Which ignore rule matches? | `git check-ignore -v <path>` |
| Re-apply `.gitattributes` | `git add --renormalize .` |
| Download one folder of a repo | `git clone --filter=blob:none --sparse <url>` then `git sparse-checkout set <dir>` |
| See a step's full diff | `git show <commit>` |
