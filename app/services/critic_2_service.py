from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from agents.critic_2 import critic_2


class Critic2Request(BaseModel):
    question: str = Field(..., min_length=1)
    primary_answer: str = Field(..., min_length=1)
    edge_case_analysis: str = Field(..., min_length=1)
    factual_critic_output: str = Field(..., min_length=1)


class Critic2Response(BaseModel):
    output_text: str


app = FastAPI(title="Critic 2 Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/invoke", response_model=Critic2Response)
def invoke(payload: Critic2Request) -> Critic2Response:
    out, _ = critic_2(
        question=payload.question,
        primary_answer=payload.primary_answer,
        edge_case_analysis=payload.edge_case_analysis,
        factual_critic_output=payload.factual_critic_output,
    )
    return Critic2Response(output_text=out.to_prompt_string())
