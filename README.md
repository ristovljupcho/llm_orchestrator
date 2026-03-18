# LLM Orchestrator

A **multi-agent LLM pipeline** that runs a user question through several stages (Expert → Critics → Revision → Summary) and returns both intermediate outputs and a final answer. Built with **LangChain**, **Groq**, and **FastAPI**, with optional **Langfuse** observability and a **web frontend**.

## Features

- **Pipeline:** Expert 1 → Expert 2 → Critic 1 → Critic 2 → Revisioner → Summarizer
- **Web UI:** Single-page app with prompt input, Summary / Full pipeline tabs, and a “View in Langfuse” link when tracing is enabled
- **Documentation:** In-app Documentation page that renders this README
- **API:** `POST /pipeline` for programmatic runs; `GET /api/docs` for README content; `GET /health` for health checks
- **Langfuse:** Optional full tracing (spans per agent, token usage, latency, model, response) with trace URL returned in the API and shown in the UI

## Tech stack

- **LangChain** – prompt templates and LLM chains
- **Groq** (`langchain-groq`) – LLM inference
- **FastAPI** – API and static frontend serving
- **Langfuse** – optional tracing and observability
- **Frontend** – vanilla HTML/CSS/JS (no framework), dark theme with purple/pink accents

## Repository layout

| Path | Description |
|------|-------------|
| `app/main.py` | FastAPI app: `POST /pipeline`, `GET /health`, `GET /api/docs`, static frontend mount |
| `frontend/index.html` | Web UI: Home (pipeline), Documentation (README), nav, results tabs |
| `pipelines/full_pipeline.py` | Runs the full pipeline via the summarizer orchestrator |
| `agents/` | Expert, Critic 1, Critic 2, Revisioner, Summarizer (prompts + LLM calls) |
| `llm_providers/` | Groq client; DeepSeek helper (not wired into pipeline) |
| `constants.py` | Prompt templates and per-agent model/temperature config |
| `config.py` | `.env` loading and app config |
| `langfuse_client.py` | Langfuse client, trace wrapper, LangChain callback handler, trace URL builder |
| `schemas.py` | Pydantic models for structured LLM outputs |
| `parse_structured.py` | Parse LLM JSON into schemas with fallbacks |

## Requirements

- **Python 3.12+**
- **Groq API key** (required)
- **Langfuse** keys (optional, for tracing and “View in Langfuse” in the UI)

Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration (.env)

Create a `.env` file in the project root:

```bash
# Required
GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.1-70b-versatile

# Optional: Langfuse (traces + "View in Langfuse" link in UI)
LANGFUSE_ENABLED=false
LANGFUSE_PUBLIC_KEY=pk_...
LANGFUSE_SECRET_KEY=sk_...
LANGFUSE_HOST=https://cloud.langfuse.com
# Optional: for direct trace links (Project Settings → Project ID in Langfuse)
# LANGFUSE_PROJECT_ID=your_project_id

# Optional: DeepSeek (helper only, not used by pipeline)
# DEEPSEEK_API_KEY=...
# DEEPSEEK_API_BASE=https://api.deepseek.com/v1
```

- `GROQ_MODEL` is the default for most agents; `constants.py` can override model/temperature per expert.
- If `LANGFUSE_ENABLED=true` but keys are missing, tracing is a no-op.

## Run

### Web UI (recommended)

Start the server:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open **http://localhost:8000** in a browser. Use **Home** to run the pipeline (prompt → Generate → Summary or Full pipeline). Use **Documentation** to read this README in the app.

### CLI

```bash
python main.py
```

You’ll be prompted for a question; the CLI prints each stage and the final summary.

### API

Health check:

```bash
curl http://localhost:8000/health
```

Run the pipeline:

```bash
curl -X POST http://localhost:8000/pipeline \
  -H "Content-Type: application/json" \
  -d '{"question": "Explain vector databases"}'
```

Response fields: `question`, `expert_technical`, `expert_alternative`, `critic_1`, `critic_2`, `revised_answer`, `summary`, and when Langfuse is enabled: `trace_id`, `trace_url`.

Documentation content (README):

```bash
curl http://localhost:8000/api/docs
```

Returns `{"content": "# LLM Orchestrator\n\n..."}`.

## Pipeline stages

1. **Expert 1 (technical)** – Primary technical answer
2. **Expert 2 (alternative)** – Different perspective / edge cases
3. **Critic 1** – Factual critique of both expert answers
4. **Critic 2** – Completeness critique (experts + Critic 1)
5. **Revisioner** – Revised answer incorporating critiques
6. **Summarizer** – Broader final summary for the user

When Langfuse is enabled, each stage is a span in one trace, and every LLM call is logged with tokens, latency, and full input/output.

## Extending the system

- Add a new agent in `agents/` (prompt + LLM call, optional `invoke_config` for Langfuse).
- Wire it into the orchestrator in `agents/summarizer.py` (and add a span if using Langfuse).
- Update the pipeline response and frontend if you expose the new output (e.g. new tab or field).

## Containerized multi-service mode

This repo now supports running each agent in a separate container while keeping one orchestrator API.
Internal service-to-service communication is LangChain-native via LangServe and `RemoteRunnable`.

### New services

- `app.main:app` -> orchestrator + frontend (`/pipeline`), container `groq-orchestrator`
- `app.services.expert_service:app`, container `groq-expert-service`
- `app.services.critic_1_service:app`, container `groq-critic-1-service`
- `app.services.critic_2_service:app`, container `groq-critic-2-service`
- `app.services.revisioner_service:app`, container `groq-revisioner-service`
- `app.services.summarizer_service:app`, container `groq-summarizer-service`

### Runtime switch

The orchestrator can run in two modes:

- Local mode (default): all agents run in-process
- Remote mode: orchestrator calls agent services over HTTP

Enable remote mode with:

```bash
AGENT_USE_REMOTE=true
AGENT_EXPERT_URL=http://expert-service:8000/expert
AGENT_CRITIC_1_URL=http://critic-1-service:8000/critic-1
AGENT_CRITIC_2_URL=http://critic-2-service:8000/critic-2
AGENT_REVISIONER_URL=http://revisioner-service:8000/revisioner
AGENT_SUMMARIZER_URL=http://summarizer-service:8000/summarizer
```

### Run with Docker Compose

```bash
docker compose -f docker-compose.agents.yml up --build
```

Then open `http://localhost:8000`.

### Cloud deployment checklist

1. Build and push image to your container registry.
2. Deploy one service per agent + one orchestrator service.
3. Expose only the orchestrator publicly; keep agent services internal/private.
4. Inject secrets via cloud secret manager (do not store `.env` in image or git).
5. Set orchestrator env vars (`AGENT_USE_REMOTE=true` + service URLs).
6. Add health checks to all services (`/health`).
7. Add autoscaling and logs/metrics/traces.

### Secrets and `.env`

- Local development: `.env` is loaded by `python-dotenv`.
- Cloud: use environment variables sourced from secret manager.
- Every agent container needs access to the LLM API key (`GROQ_API_KEY`) because each service calls the LLM provider directly.


