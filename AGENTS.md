# Sherpa — Agent Instructions

## Quick start
```sh
make install    # .venv + .[dev] + pre-commit hooks
make dev        # uvicorn app.main:app with reload
```

## Quality gates (run in CI order)
```sh
make format     # ruff format + ruff check --fix
make lint       # ruff check app tests evals
make typecheck  # mypy --strict app (only app/, not tests/evals)
make test       # pytest (asyncio_mode=auto, filterwarnings=error)
make cov        # pytest --cov=app --cov-report=term-missing
```

CI also runs: `bandit -c pyproject.toml -r app`, `python -m evals.run`, Docker build.

## Architecture
Single-package (`app/`), Clean Architecture with ports/adapters. Dependency direction is strictly inward: **domain → application → infrastructure → presentation** (never outward).

| Layer | Dir | Rules |
|-------|-----|-------|
| domain | `app/domain/` | Pure business logic, zero external imports |
| application | `app/application/` | Use-cases (rag, agents, ingestion), depends on domain ports |
| infrastructure | `app/infrastructure/` | Adapter implementations (retrieval, llm, cache, persistence, orchestration) |
| presentation | `app/presentation/` | FastAPI app, routers, pydantic schemas. Composition root: `dependencies.py` with `@lru_cache` singletons |

## Testing
- `pytest` (no external services needed — in-memory adapters are used by default)
- `conftest.py` clears all `@lru_cache` singletons before/after every test
- Single test: `pytest tests/test_rag.py -k test_ask`
- `filterwarnings=error` in pyproject.toml — treat all warnings as errors
- `asyncio_mode = auto` — async tests are auto-detected

## Important gotchas
- **Extras are split**: `.[dev]` includes everything (rag, data, observability, agents). Install with `pip install -e ".[dev]"`.
- **mypy strict** runs on `app/` only (`make typecheck`), not tests or evals
- **All env vars** are `SHERPA_*` via `pydantic-settings` in `app/config.py`. See `.env.example`.
- **No lockfile** — project uses hatchling build backend
- **Pre-commit** commits must use conventional format (`conventional-pre-commit` hook on commit-msg). Run: `make precommit`
- **Alembic migrations** only auto-run on startup when `SHERPA_ENV != production`. In prod, run manually: `make migrate`
- **Docker stack**: `make up` starts qdrant + postgres + redis + api
- **Evals**: `make evals` (RAG golden set), `make judge` (LLM-judge, requires Anthropic API key)
- **docs/AGENTS.md** documents the product's AI tutoring agents (LangGraph), not instructions for AI coding agents

### Prometheus metrics (`GET /metrics`)
| Metric | Type | Labels |
|--------|------|--------|
| `sherpa_http_requests_total` | Counter | method, path, status |
| `sherpa_http_request_duration_seconds` | Histogram | method, path |
| `sherpa_circuit_breaker_state` | Gauge (0/1/2) | name |
| `sherpa_circuit_breaker_trips_total` | Counter | name |
| `sherpa_cache_hits_total` / `sherpa_cache_misses_total` | Counter | cache (llm/embedding) |
| `sherpa_rate_limit_blocked_total` | Counter | limiter (fixed_window/quota) |

### Production adapters (Redis-backed)
When `SHERPA_CACHE_BACKEND=redis`, the app uses distributed adapters instead of in-memory:
- `RedisFixedWindowRateLimiter` — rate limiting shared across Cloud Run instances
- `RedisDailyRequestQuota` — per-day quota shared across instances
- `RedisDailyTokenBudget` — daily LLM token budget shared across instances
All fall back to in-memory when `cache_backend=memory` (default for dev).

### Production settings in `infra/cloudrun.yaml`
- `containerConcurrency: 40`, `maxScale: 10` — max ~400 concurrent requests
- CPU `2`, memory `1Gi`
- `SHERPA_AUTH_ENABLED`, `SHERPA_RATE_LIMIT_ENABLED`, `SHERPA_QUOTA_ENABLED` all `true`
- Backends: `anthropic` (LLM), `hybrid` (retrieval), `sql` (memory), `redis` (cache)
- DB pool: `pool_size=20`, `max_overflow=10`, `pool_pre_ping=True`, `pool_recycle=300` (Postgres only; skipped for SQLite)
