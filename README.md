# LLM Orchestrator (Groq + FastAPI)

This project is a **multi-agent LLM orchestration demo**: it runs the same user question through multiple “agent” stages (experts → critics → revision → summary) and returns **both intermediate outputs and the final answer**. It uses:

- **LangChain** to compose prompts + models
- **Groq** (via `langchain_groq.ChatGroq`) for fast LLM inference
- **FastAPI** to expose the pipeline over HTTP
- **Langfuse** (optional) to trace the run and record each stage as a span

## What the pipeline does

Given an input question, `pipelines/full_pipeline.py` executes:

1. **Expert 1 (technical)** → deep, technical answer
2. **Expert 2 (alternative)** → a different perspective / reasoning style
3. **Critic 1** → critiques both expert answers
4. **Critic 2** → critiques experts + Critic 1 (adds additional insights)
5. **Revisioner** → produces the best revised final answer from critiques
6. **Summarizer** → produces a short bullet summary of the revised answer

If Langfuse is enabled, each stage is captured as a span under a single trace.

## Repository layout

- `main.py`: interactive CLI runner (prompts for a question and prints each stage)
- `app/main.py`: FastAPI app (`POST /pipeline`, `GET /health`)
- `pipelines/full_pipeline.py`: pipeline orchestration (and Langfuse spans)
- `agents/`: individual agent functions (prompt + LLM call)
- `llm_providers/`: LLM factory helpers (Groq is used by the pipeline; DeepSeek helper exists but is not wired into the pipeline yet)
- `constants.py`: prompt templates + per-expert model/temperature config
- `config.py`: `.env` loading and runtime configuration
- `langfuse_client.py`: Langfuse wrapper (falls back to safe no-op tracing when disabled)

## Requirements

- Python **3.12+**
- A **Groq API key**
- (Optional) Langfuse keys if you want traces

Install dependencies:

```sh
pip install -r requirements.txt
```

## Configuration (.env)

Create a `.env` file:

```bash
GROQ_API_KEY=your_groq_key
GROQ_MODEL=llama-3.1-70b-versatile

# Optional: Langfuse tracing
LANGFUSE_ENABLED=false
LANGFUSE_PUBLIC_KEY=pk_...
LANGFUSE_SECRET_KEY=sk_...
LANGFUSE_HOST=https://cloud.langfuse.com

# Optional: DeepSeek (helper exists, not used by pipeline today)
DEEPSEEK_API_KEY=your_deepseek_key
DEEPSEEK_API_BASE=https://api.deepseek.com/v1
```

Notes:

- `GROQ_MODEL` is the **default** model for most agents, but `constants.py` can override model/temperature per expert type.
- If `LANGFUSE_ENABLED=true` but keys are missing, the code safely falls back to no-op tracing.

## Run (CLI)

```sh
python main.py
```

You’ll be prompted for a question; the program prints every stage: experts, critics, revised answer, summary.

## Run (API)

Start the server:

```sh
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Health check:

```sh
curl http://localhost:8000/health
```

Run the pipeline:

```sh
curl -X POST http://localhost:8000/pipeline ^
  -H "Content-Type: application/json" ^
  -d "{\"question\": \"Explain vector databases\"}"
```

Response shape (fields):

- `question`
- `expert_technical`
- `expert_alternative`
- `critic_1`
- `critic_2`
- `revised_answer`
- `summary`

## Extending the system

Common extensions:

- Add a new agent in `agents/` (prompt + LLM call)
- Wire it into `pipelines/full_pipeline.py` (and optionally add a Langfuse span)
- Expose it via the API by updating the response model in `app/main.py`
