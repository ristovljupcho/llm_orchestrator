from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from pipelines.full_pipeline import run_full_pipeline

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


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


if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
