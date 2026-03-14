from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from agents.critic_1 import critic_1


class Critic1Request(BaseModel):
    question: str = Field(..., min_length=1)
    primary_answer: str = Field(..., min_length=1)
    edge_case_analysis: str = Field(..., min_length=1)


class Critic1Response(BaseModel):
    output_text: str


app = FastAPI(title="Critic 1 Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/invoke", response_model=Critic1Response)
def invoke(payload: Critic1Request) -> Critic1Response:
    out, _ = critic_1(
        question=payload.question,
        primary_answer=payload.primary_answer,
        edge_case_analysis=payload.edge_case_analysis,
    )
    return Critic1Response(output_text=out.to_prompt_string())
