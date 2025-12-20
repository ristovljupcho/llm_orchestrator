import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from pipelines.full_pipeline import run_full_pipeline


class PipelineRequest(BaseModel):
    """Payload schema for running the Groq pipeline."""

    question: str = Field(..., min_length=1, description="User question to send through the pipeline.")


class PipelineResponse(BaseModel):
    """Response schema with all intermediate agent outputs."""

    question: str
    expert_technical: str
    expert_alternative: str
    critic_1: str
    critic_2: str
    revised_answer: str
    summary: str


app = FastAPI(
    title="LLM Orchestrator API",
    description="Expose the multi-agent Groq pipeline over HTTP.",
    version="1.0.0",
)

_default_cors_allow_origins = [
    "http://localhost:8001",
    "http://127.0.0.1:8001",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

_cors_allow_origins_env = os.getenv("CORS_ALLOW_ORIGINS", "").strip()
_cors_allow_origins = (
    ["*"]
    if _cors_allow_origins_env == "*"
    else [o.strip() for o in _cors_allow_origins_env.split(",") if o.strip()] or _default_cors_allow_origins
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_allow_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health_check():
    """Simple health-check endpoint for load balancers."""
    return {"status": "ok"}


@app.post("/pipeline", response_model=PipelineResponse, tags=["pipeline"])
def run_pipeline(payload: PipelineRequest):
    """
    Run the full Groq pipeline and return every agent response.
    """
    try:
        result = run_full_pipeline(payload.question)
        return {"question": payload.question, **result}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
