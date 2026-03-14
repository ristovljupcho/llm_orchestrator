from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel, Field

from agents.summarizer import summarize_revised_answer


class SummarizerRequest(BaseModel):
    revised_answer: str = Field(..., min_length=1)


class SummarizerResponse(BaseModel):
    summary: str


app = FastAPI(title="Summarizer Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/invoke", response_model=SummarizerResponse)
def invoke(payload: SummarizerRequest) -> SummarizerResponse:
    out = summarize_revised_answer(payload.revised_answer)
    return SummarizerResponse(summary=out.summary)
