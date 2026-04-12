# LLM Orchestrator

A multi-agent LLM system built with FastAPI + LangChain + Groq.

It can run in two modes:
- local in-process pipeline (single app)
- remote containerized pipeline (one orchestrator + one container per agent)

The app includes a web UI, pipeline API, container control API, and audit logging for container actions.
It now also stores persistent chat history in Postgres.

## What It Does

A user question flows through these stages:
1. Expert (primary answer)
2. Expert (edge-case / alternative analysis)
3. Critic 1 (factual critique)
4. Critic 2 (completeness critique)
5. Revisioner (improved answer)
6. Summarizer (final user-facing summary)

The API returns all intermediate outputs plus the final summary.

## Architecture

### Services

- `groq-orchestrator`
  - FastAPI app (`app/main.py`)
  - serves API
  - orchestrates multi-agent flow
  - optionally controls container lifecycle through Docker socket
- `front-end`
  - dedicated Nginx container for the web UI
  - proxies `/api`, `/pipeline`, and `/health` to the orchestrator
- `groq-expert-service`
  - LangServe endpoint: `/expert`
- `groq-critic-1-service`
  - LangServe endpoint: `/critic-1`
- `groq-critic-2-service`
  - LangServe endpoint: `/critic-2`
- `groq-revisioner-service`
  - LangServe endpoint: `/revisioner`
- `groq-summarizer-service`
  - LangServe endpoint: `/summarizer`
- `llm-orchestrator-postgres`
  - private Postgres container for chat history persistence

### High-Level Data Flow

```text
Browser/UI
  -> GET /api/conversations
  -> POST /pipeline (orchestrator)
  -> Expert (technical)
  -> Expert (alternative)
  -> Critic 1
  -> Critic 2
  -> Revisioner
  -> Summarizer
  -> persist messages + pipeline run in Postgres
  -> aggregated response to UI
```

### Container Communication

In remote mode, the orchestrator uses internal service DNS names from Docker Compose:
- `http://expert-service:8000/expert`
- `http://critic-1-service:8000/critic-1`
- `http://critic-2-service:8000/critic-2`
- `http://revisioner-service:8000/revisioner`
- `http://summarizer-service:8000/summarizer`

Transport is HTTP through LangServe/`RemoteRunnable`.

## Runtime Modes

### Local mode
- `AGENT_USE_REMOTE=false` (default)
- Agents execute in-process from `agents/*.py`

### Remote mode
- `AGENT_USE_REMOTE=true`
- Orchestrator calls each agent over HTTP
- Recommended for containerized deployments and service isolation

## API Surface

### Pipeline

- `GET /health`
  - returns `{ "status": "ok" }`
- `POST /pipeline`
  - request: `{ "question": "...", "conversation_id": "optional" }`
  - response fields:
    - `conversation_id`
    - `question`
    - `expert_technical`
    - `expert_alternative`
    - `critic_1`
    - `critic_2`
    - `revised_answer`
    - `summary`
    - `user_message_id`
    - `assistant_message_id`
    - `trace_id` (optional)
    - `trace_url` (optional)

### Chat History

- `GET /api/conversations`
  - returns saved conversations ordered by most recently updated
- `POST /api/conversations`
  - creates an empty conversation row
- `GET /api/conversations/{conversation_id}`
  - returns:
    - conversation metadata
    - ordered message history
    - latest persisted pipeline run

### Docs

- `GET /api/docs`
  - returns `{ "content": "<README markdown>" }`

### Container Management

- `GET /api/containers/status`
  - returns status for managed containers:
    - `name`, `state`, `status`, `health`
    - `uptime_seconds`, `started_at`, `restart_count`
    - `cooldown_remaining_seconds`, `protected`

- `POST /api/containers/{container_name}/action`
  - body: `{ "action": "start|stop|restart" }`
  - server-side protections:
    - orchestrator container is protected (`groq-orchestrator`)
    - cooldown lock enforced (`429` when active)
    - action allow-list (`start`, `stop`, `restart`)

- `GET /api/containers/audit?limit=...`
  - returns action timeline (newest first)
  - each item includes:
    - `timestamp`, `container`, `action`, `result`
    - `detail`, `state_before`, `state_after`

## Frontend Architecture

Frontend is split into modular files:

- `frontend/index.html`
  - app shell, favicon, CSS/JS includes
- `frontend/css/main.css`
  - global styling
- `frontend/js/app.js`
  - app bootstrap + page routing only
- `frontend/js/pages/homePage.js`
  - full Home page behavior (`/pipeline`, result tabs, stage rendering)
- `frontend/js/pages/containersPage.js`
  - full Containers behavior (status, actions, cooldown, realtime counters)
- `frontend/js/pages/auditPage.js`
  - full Audit behavior (timeline fetch/render/polling)
- `frontend/js/pages/docsPage.js`
  - full Docs behavior (`/api/docs` fetch and rendering)
- `frontend/js/shared/api.js`
  - shared fetch helpers
- `frontend/js/shared/modal.js`
  - shared confirmation modal
- `frontend/js/shared/markdown.js`
  - shared markdown renderers
- `frontend/js/shared/utils.js`
  - shared formatters/state helpers
- `frontend/fragments/navbar.html`
- `frontend/fragments/home.html`
- `frontend/fragments/containers.html`
- `frontend/fragments/audit.html`
- `frontend/fragments/docs.html`
- `frontend/fragments/modal.html`

`app.js` loads fragments and mounts them into `#appRoot`.

### UI Pages

- Home
  - persistent conversation sidebar
  - conversation transcript
  - pipeline execution + summary/full-pipeline tabs
- Containers
  - states, action buttons, cooldown, uptime, restart count
  - transient UI states:
    - `deploying` when start is in flight
    - `restarting` when restart is in flight
    - `exiting` when stop is in flight
- Audit
  - container action timeline
- Docs
  - renders `README.md`

## LLM + Chain Design

### Prompt and model config

- prompts and per-agent model settings: `constants.py`
- default provider config: `config.py` + `llm_providers/groq.py`
- structured outputs: `schemas.py`
- robust parsing and fallback repair: `parse_structured.py`

### Pipeline orchestrator

- entrypoint: `pipelines/full_pipeline.py`
- orchestration logic: `agents/summarizer.py`
  - chooses local vs remote mode
  - runs ordered stages
  - returns aggregated outputs

### Observability

- optional Langfuse integration: `langfuse_client.py`
- one trace per pipeline run
- callback handler logs model, tokens, latency, generations
- `trace_id` and `trace_url` returned to UI when enabled

## Repository Layout

- `app/main.py` - API server + static frontend mount
- `app/services/*.py` - LangServe wrappers for each remote agent
- `agents/*.py` - core agent logic and orchestrator
- `pipelines/full_pipeline.py` - pipeline entrypoint
- `constants.py` - prompts, per-stage model/temperature
- `schemas.py` - structured output schemas
- `parse_structured.py` - JSON extraction/repair/validation
- `config.py` - env loading
- `langfuse_client.py` - tracing integration
- `frontend/` - modular UI assets
- `docker-compose.agents.yml` - multi-container deployment
- `Dockerfile.frontend` - frontend image
- `nginx/frontend.conf` - frontend static hosting + API proxy config
- `db.py` - SQLAlchemy engine/session/bootstrap
- `db_models.py` - Postgres-backed conversation/message/pipeline-run models
- `chat_history.py` - persistence helpers and serializers
- `Dockerfile` - service image

## Environment Variables

### Example `.env`

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
AGENT_USE_REMOTE=false

DATABASE_URL=postgresql://postgres:postgres@database:5432/llm_orchestrator

AGENT_EXPERT_URL=http://expert-service:8000/expert
AGENT_CRITIC_1_URL=http://critic-1-service:8000/critic-1
AGENT_CRITIC_2_URL=http://critic-2-service:8000/critic-2
AGENT_REVISIONER_URL=http://revisioner-service:8000/revisioner
AGENT_SUMMARIZER_URL=http://summarizer-service:8000/summarizer

LANGFUSE_ENABLED=false
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=https://cloud.langfuse.com
LANGFUSE_PROJECT_ID=

CONTAINER_ACTION_COOLDOWN_SECONDS=8
CONTAINER_AUDIT_LOG_LIMIT=500
POSTGRES_DB=llm_orchestrator
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

DEEPSEEK_API_KEY=
DEEPSEEK_API_BASE=
```

### Required

- `GROQ_API_KEY`

### Common

- `GROQ_MODEL` (default fallback model)
- `AGENT_USE_REMOTE`
- `DATABASE_URL`
- `AGENT_EXPERT_URL`
- `AGENT_CRITIC_1_URL`
- `AGENT_CRITIC_2_URL`
- `AGENT_REVISIONER_URL`
- `AGENT_SUMMARIZER_URL`

### Langfuse (optional)

- `LANGFUSE_ENABLED`
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_HOST`
- `LANGFUSE_PROJECT_ID`

### Container control tuning

- `CONTAINER_ACTION_COOLDOWN_SECONDS` (default: `8`)
- `CONTAINER_AUDIT_LOG_LIMIT` (default: `500`)
- `POSTGRES_DB` (Compose default: `llm_orchestrator`)
- `POSTGRES_USER` (Compose default: `postgres`)
- `POSTGRES_PASSWORD` (Compose default: `postgres`)

### Optional helper provider

- `DEEPSEEK_API_KEY`
- `DEEPSEEK_API_BASE`

## Run

### Local app

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open: `http://localhost:8000`

### Docker Compose

```bash
docker compose -f docker-compose.agents.yml up --build
```

Open UI: `http://localhost:8080`

API stays on: `http://localhost:8000`

## Docker Notes

Container actions from the UI/API require Docker socket access in orchestrator.

Compose includes:

```yaml
volumes:
  - /var/run/docker.sock:/var/run/docker.sock:ro
```

Without this mount, `/api/containers/status` and action endpoints cannot control/read container state.

Postgres runs as a separate internal container and is not exposed publicly by default.

## Security Notes

- Keep agent services private/internal; expose only orchestrator publicly.
- Keep Postgres private/internal; only the orchestrator needs database access.
- Do not commit real secrets in `.env`.
- Docker socket access is powerful even in read-only mount scenarios; restrict where this stack runs.
- Orchestrator and Postgres containers are hard-protected from UI/API actions to prevent accidental outages.

## Troubleshooting

### `.env not found`
Create `.env` in project root.

### Groq model decommissioned
Use a supported model (example: `llama-3.3-70b-versatile`).

### Containers page empty
Ensure frontend files are rebuilt and browser cache is cleared.

### Container actions return 429
Cooldown lock is active. Wait for `cooldown_remaining_seconds` to reach zero.

### Container control endpoints fail
Verify Docker socket mount is present and accessible by orchestrator.

## Extending

### Add a new agent stage
1. Implement agent logic in `agents/`.
2. Add service wrapper in `app/services/` if remote mode needs it.
3. Wire stage into orchestrator sequence in `agents/summarizer.py`.
4. Update response contract/UI rendering as needed.

### Add UI page
1. Create fragment in `frontend/fragments/`.
2. Update `frontend/js/app.js` bootstrap and nav routing.
3. Style in `frontend/css/main.css`.

---

This README is the source for the in-app Docs page (`GET /api/docs`).
