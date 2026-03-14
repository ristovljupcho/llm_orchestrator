from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from agents.revisioner import revisioner


class RevisionerRequest(BaseModel):
    question: str = Field(..., min_length=1)
    primary_answer: str = Field(..., min_length=1)
    edge_case_analysis: str = Field(..., min_length=1)
    factual_critic_output: str = Field(..., min_length=1)
    completeness_critic_output: str = Field(..., min_length=1)


class RevisionerResponse(BaseModel):
    revised_answer: str


app = FastAPI(title="Revisioner Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/invoke", response_model=RevisionerResponse)
def invoke(payload: RevisionerRequest) -> RevisionerResponse:
    out, _ = revisioner(
        question=payload.question,
        primary_answer=payload.primary_answer,
        edge_case_analysis=payload.edge_case_analysis,
        factual_critic_output=payload.factual_critic_output,
        completeness_critic_output=payload.completeness_critic_output,
    )
    return RevisionerResponse(revised_answer=out.revised_answer)
