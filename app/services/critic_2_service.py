from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from langchain_core.runnables import RunnableLambda
from langserve import add_routes

from agents.critic_2 import critic_2


def run_critic_2(payload: dict[str, Any]) -> dict[str, Any]:
    out, _ = critic_2(
        question=payload["question"],
        primary_answer=payload["primary_answer"],
        edge_case_analysis=payload["edge_case_analysis"],
        factual_critic_output=payload["factual_critic_output"],
    )
    return {"output_text": out.to_prompt_string()}


app = FastAPI(title="Critic 2 Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


add_routes(app, RunnableLambda(run_critic_2), path="/critic-2")
