from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from langchain_core.runnables import RunnableLambda
from langserve import add_routes

from agents.summarizer import summarize_revised_answer


def run_summarizer(payload: dict[str, Any]) -> dict[str, Any]:
    out = summarize_revised_answer(payload["revised_answer"])
    return {"summary": out.summary}


app = FastAPI(title="Summarizer Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


add_routes(app, RunnableLambda(run_summarizer), path="/summarizer")
