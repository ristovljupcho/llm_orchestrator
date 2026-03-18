from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from langchain_core.runnables import RunnableLambda
from langserve import add_routes

from agents.expert import expert


def run_expert(payload: dict[str, Any]) -> dict[str, Any]:
    out, _ = expert(
        question=payload["question"],
        expert_type=payload["expert_type"],
        primary_answer=payload.get("primary_answer"),
    )
    return {
        "output_text": out.to_prompt_string(),
        "primary_answer": getattr(out, "primary_answer", None),
    }


app = FastAPI(title="Expert Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


add_routes(app, RunnableLambda(run_expert), path="/expert")
