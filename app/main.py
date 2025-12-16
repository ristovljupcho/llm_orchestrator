from fastapi import FastAPI, HTTPException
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
