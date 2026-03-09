from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from langfuse_client import get_trace_url
from pipelines.full_pipeline import run_full_pipeline

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"
README_PATH = ROOT_DIR / "README.md"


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
    trace_id: str | None = None
    trace_url: str | None = None


app = FastAPI(
    title="LLM Orchestrator API",
    description="Expose the multi-agent Groq pipeline over HTTP.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health_check():
    """Simple health-check endpoint for load balancers."""
    return {"status": "ok"}


@app.get("/api/docs", tags=["docs"])
def get_docs():
    """Return README.md content for the Docs page."""
    if not README_PATH.is_file():
        raise HTTPException(status_code=404, detail="README not found")
    try:
        content = README_PATH.read_text(encoding="utf-8")
        return {"content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/pipeline", response_model=PipelineResponse, tags=["pipeline"])
def run_pipeline(payload: PipelineRequest):
    """
    Run the full Groq pipeline and return every agent response.
    """
    try:
        result = run_full_pipeline(payload.question)
        trace_id = result.get("trace_id")
        trace_url = get_trace_url(trace_id) if trace_id else None
        return {
            "question": payload.question,
            **result,
            "trace_url": trace_url,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
