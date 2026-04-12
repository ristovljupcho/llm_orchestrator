# LLM Orchestrator

## Explanation

`LLM Orchestrator` is a multi-agent question-answering system built around a structured reasoning pipeline instead of a single one-shot model response.

The project is designed to improve answer quality by splitting one user question into multiple specialized stages. Instead of asking one model to do everything at once, the system first generates a strong primary answer, then analyzes edge cases, critiques factual correctness, critiques completeness, revises the response, and finally prepares a user-facing summary.

This makes the system more useful for technical and analytical prompts because it is better at:

- reducing shallow one-pass answers
- surfacing missing assumptions and edge cases
- improving clarity and completeness
- producing a final answer that is easier for the user to read
- preserving intermediate outputs for inspection and debugging

The application includes:

- a FastAPI backend
- a modular frontend UI
- a local in-process execution mode
- a remote containerized multi-service mode
- persistent chat history in Postgres
- optional Langfuse tracing

## Workflow

The full workflow is:

1. The user submits a question from the frontend or directly through `POST /pipeline`.
2. The orchestrator receives the request in [main.py](C:/Users/risto/PycharmProjects/llm_orchestrator/app/main.py).
3. The pipeline entrypoint in [full_pipeline.py](C:/Users/risto/PycharmProjects/llm_orchestrator/pipelines/full_pipeline.py) forwards the question to the host orchestrator in [summarizer.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/summarizer.py).
4. The orchestrator runs the agent stages in sequence.
5. Intermediate outputs are collected into one aggregated response.
6. The final summary is returned to the client.
7. The conversation and latest pipeline run are persisted in Postgres.
8. If Langfuse is enabled, a trace is created and linked to the run.

High-level flow:

```text
User
  -> Frontend / API
  -> Orchestrator
  -> Expert 1
  -> Expert 2
  -> Critic 1
  -> Critic 2
  -> Revisioner
  -> Summarizer
  -> Final response
  -> Conversation + pipeline persistence
```

The system supports two execution modes:

### Local mode

- `AGENT_USE_REMOTE=false`
- all agent logic runs inside the same Python application process

### Remote mode

- `AGENT_USE_REMOTE=true`
- the orchestrator communicates with dedicated agent services over HTTP through LangServe endpoints

## Explaining Every LLM Instance

The project uses several LLM-backed stages. Each stage has a narrow role in the reasoning chain.

### Expert 1

File: [expert.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/expert.py)

Role:
- primary solver
- produces the main answer to the user question
- focuses on correctness, clarity, structure, and usefulness

Prompt source:
- [constants.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/constants.py) via `EXPERT_PRIMARY_PROMPT`

Model:
- `llama-3.3-70b-versatile`

Why it exists:
- to create the strongest initial solution before critique begins

Structured output:
- `primary_answer`
- `assumptions`
- `confidence`

### Expert 2

File: [expert.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/expert.py)

Role:
- edge-case and alternative-path analyst
- does not solve the problem from scratch
- inspects the primary answer and looks for risks, limitations, and alternatives

Prompt source:
- [constants.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/constants.py) via `EXPERT_EDGE_PROMPT`

Model:
- `llama-3.1-8b-instant`

Why it exists:
- to widen the reasoning space
- to catch practical issues the first answer may ignore

Structured output:
- `edge_cases`
- `limitations`
- `alternative_approaches`
- `risk_level`

### Critic 1

File: [critic_1.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/critic_1.py)

Role:
- factual critic
- checks whether the proposed reasoning is technically correct

Prompt source:
- [constants.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/constants.py) via `CRITIC_FIRST_PROMPT`

Model behavior:
- uses the default configured Groq model from [config.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/config.py)
- low temperature for stable critique

Why it exists:
- to identify incorrect claims, unsupported assumptions, and technical mistakes

Structured output:
- `correctness_issues`
- `unsupported_claims`
- `technical_errors`
- `verdict`

### Critic 2

File: [critic_2.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/critic_2.py)

Role:
- completeness critic
- evaluates whether the answer is complete, readable, and usable

Prompt source:
- [constants.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/constants.py) via `CRITIC_SECOND_PROMPT`

Why it exists:
- to identify missing information, weak structure, and places where the answer needs improvement

Structured output:
- `missing_information`
- `structure_problems`
- `suggested_improvements`
- `completeness_score`

### Revisioner

File: [revisioner.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/revisioner.py)

Role:
- integration and improvement stage
- combines the primary answer with the feedback from both critics and the edge-case analysis

Prompt source:
- [constants.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/constants.py) via `REVISIONER_PROMPT`

Why it exists:
- to turn many partial evaluations into one stronger revised answer

Structured output:
- `revised_answer`
- `changes_made`

### Summarizer

File: [summarizer.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/summarizer.py)

Role:
- final user-facing summarization layer
- transforms the revised answer into the final response returned to the user
- also acts as the host orchestrator for the whole pipeline

Prompt source:
- [constants.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/constants.py) via `SUMMARIZER_PROMPT`

Why it exists:
- to preserve the improved reasoning while making the final answer easier to consume

Structured output:
- `summary`
- `key_points`

### Parsing and Structured Outputs

The project does not rely on raw free-form text alone.

Parsing and validation are handled through:

- [parse_structured.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/parse_structured.py)
- [schemas.py](C:/Users/risto/PycharmProjects/llm_orchestrator/core/schemas.py)

This gives the pipeline a more stable contract between stages and reduces failure caused by malformed model output.

## Technologies Used

The project combines backend, frontend, orchestration, persistence, and observability technologies.

### Backend

- Python
- FastAPI
- Uvicorn
- SQLAlchemy
- Pydantic

### LLM and orchestration

- LangChain
- LangServe
- Groq

### Persistence and observability

- PostgreSQL
- Langfuse

### Frontend

- HTML
- CSS
- JavaScript
- Nginx

### Infrastructure

- Docker
- Docker Compose

## Architecture

Main structure:

- [app](C:/Users/risto/PycharmProjects/llm_orchestrator/app) for API and service wrappers
- [agents](C:/Users/risto/PycharmProjects/llm_orchestrator/agents) for reasoning stages
- [core](C:/Users/risto/PycharmProjects/llm_orchestrator/core) for config, prompt constants, schemas, parsing, and tracing
- [data](C:/Users/risto/PycharmProjects/llm_orchestrator/data) for persistence
- [frontend](C:/Users/risto/PycharmProjects/llm_orchestrator/frontend) for UI
- [llm_providers](C:/Users/risto/PycharmProjects/llm_orchestrator/llm_providers) for provider integrations
- [pipelines](C:/Users/risto/PycharmProjects/llm_orchestrator/pipelines) for pipeline entrypoints
- [nginx](C:/Users/risto/PycharmProjects/llm_orchestrator/nginx) for frontend server config
- [scripts](C:/Users/risto/PycharmProjects/llm_orchestrator/scripts) for helper scripts

Important files:

- [main.py](C:/Users/risto/PycharmProjects/llm_orchestrator/app/main.py)
- [summarizer.py](C:/Users/risto/PycharmProjects/llm_orchestrator/agents/summarizer.py)
- [full_pipeline.py](C:/Users/risto/PycharmProjects/llm_orchestrator/pipelines/full_pipeline.py)
- [docker-compose.agents.yml](C:/Users/risto/PycharmProjects/llm_orchestrator/docker-compose.agents.yml)
- [main.css](C:/Users/risto/PycharmProjects/llm_orchestrator/frontend/css/main.css)
- [app.js](C:/Users/risto/PycharmProjects/llm_orchestrator/frontend/js/app.js)

## API Overview

### Core endpoints

- `GET /health`
- `POST /pipeline`
- `GET /api/conversations`
- `POST /api/conversations`
- `GET /api/conversations/{conversation_id}`
- `DELETE /api/conversations/{conversation_id}`
- `GET /api/docs`

### Container management endpoints

- `GET /api/containers/status`
- `POST /api/containers/{container_name}/action`
- `GET /api/containers/audit`

## Frontend Overview

The frontend is modular and page-based.

Main views:

- Home
- Containers
- Audit
- Docs

Main frontend features:

- persistent conversation sidebar
- prompt input and generation flow
- summary tab
- full pipeline tab
- Langfuse link when tracing is enabled
- container control dashboard
- audit timeline

## How To Get It Running

### 1. Create `.env`

Example:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
AGENT_USE_REMOTE=false

DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/llm_orchestrator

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
```

### 2. Run locally without Docker

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

- `http://localhost:8000`

### 3. Run the full multi-container stack

```bash
docker compose -f docker-compose.agents.yml up --build
```

Open:

- frontend: `http://localhost:8080`
- orchestrator API: `http://localhost:8000`

### 4. Frontend rebuild command

If you changed files under `frontend/`, rebuild the frontend container with:

```powershell
docker compose -f docker-compose.agents.yml build --no-cache front-end
docker compose -f docker-compose.agents.yml up -d --force-recreate front-end
```

## Environment Variables

### Required

- `GROQ_API_KEY`

### Common

- `GROQ_MODEL`
- `AGENT_USE_REMOTE`
- `DATABASE_URL`
- `AGENT_EXPERT_URL`
- `AGENT_CRITIC_1_URL`
- `AGENT_CRITIC_2_URL`
- `AGENT_REVISIONER_URL`
- `AGENT_SUMMARIZER_URL`

### Optional Langfuse settings

- `LANGFUSE_ENABLED`
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`
- `LANGFUSE_HOST`
- `LANGFUSE_PROJECT_ID`

## Important Notes

### Why this system is useful

This architecture is useful because it separates reasoning into explicit steps. That makes the system easier to improve, easier to debug, and more reliable than a single prompt-response flow.

### Persistence

Conversation history and pipeline results are stored in Postgres through:

- [db.py](C:/Users/risto/PycharmProjects/llm_orchestrator/data/db.py)
- [db_models.py](C:/Users/risto/PycharmProjects/llm_orchestrator/data/db_models.py)
- [chat_history.py](C:/Users/risto/PycharmProjects/llm_orchestrator/data/chat_history.py)

### Observability

Langfuse integration is optional, but when enabled it provides:

- trace creation per run
- LangChain callback logging
- token and latency visibility
- trace links returned to the UI

### Container control

The orchestrator can inspect and manage selected containers through Docker socket access. Protected containers cannot be stopped or restarted through the UI.

## Troubleshooting

### `.env` missing

Create `.env` in the project root.

### `GROQ_API_KEY` missing

The app will fail to initialize model access if the key is not present.

### Frontend changes not visible

Rebuild the frontend container and hard refresh the browser.

### Containers page empty or unavailable

Check Docker socket access and verify the orchestrator container is running.

### Pipeline errors

Check:

- orchestrator logs
- agent service logs
- Langfuse traces if enabled

## Other Important Things

### Remote agent services

In remote mode, the orchestrator communicates with:

- `http://expert-service:8000/expert`
- `http://critic-1-service:8000/critic-1`
- `http://critic-2-service:8000/critic-2`
- `http://revisioner-service:8000/revisioner`
- `http://summarizer-service:8000/summarizer`

### Source of the Docs page

This `README.md` is used by the in-app Docs page through `GET /api/docs`.
