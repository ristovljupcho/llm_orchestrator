from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from langchain_core.runnables import RunnableLambda
from langserve import add_routes

from agents.critic_1 import critic_1


def run_critic_1(payload: dict[str, Any]) -> dict[str, Any]:
    out, _ = critic_1(
        question=payload["question"],
        primary_answer=payload["primary_answer"],
        edge_case_analysis=payload["edge_case_analysis"],
    )
    return {"output_text": out.to_prompt_string()}


app = FastAPI(title="Critic 1 Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


add_routes(app, RunnableLambda(run_critic_1), path="/critic-1")
