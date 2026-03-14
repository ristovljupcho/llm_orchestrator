from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from agents.expert import expert


class ExpertRequest(BaseModel):
    question: str = Field(..., min_length=1)
    expert_type: str = Field(..., pattern="^(technical|alternative)$")
    primary_answer: str | None = None


class ExpertResponse(BaseModel):
    output_text: str
    primary_answer: str | None = None


app = FastAPI(title="Expert Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/invoke", response_model=ExpertResponse)
def invoke(payload: ExpertRequest) -> ExpertResponse:
    out, _ = expert(
        question=payload.question,
        expert_type=payload.expert_type,
        primary_answer=payload.primary_answer,
    )
    primary_answer = getattr(out, "primary_answer", None)
    return ExpertResponse(output_text=out.to_prompt_string(), primary_answer=primary_answer)
