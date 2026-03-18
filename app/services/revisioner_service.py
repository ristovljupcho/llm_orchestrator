from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from langchain_core.runnables import RunnableLambda
from langserve import add_routes

from agents.revisioner import revisioner


def run_revisioner(payload: dict[str, Any]) -> dict[str, Any]:
    out, _ = revisioner(
        question=payload["question"],
        primary_answer=payload["primary_answer"],
        edge_case_analysis=payload["edge_case_analysis"],
        factual_critic_output=payload["factual_critic_output"],
        completeness_critic_output=payload["completeness_critic_output"],
    )
    return {"revised_answer": out.revised_answer}


app = FastAPI(title="Revisioner Agent Service", version="1.0.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


add_routes(app, RunnableLambda(run_revisioner), path="/revisioner")
