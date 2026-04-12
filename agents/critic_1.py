from __future__ import annotations

from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from core.constants import CRITIC_FIRST_PROMPT
from core.parse_structured import parse_structured
from core.schemas import Critic1Output

llm = get_groq().bind(temperature=0.15)
prompt = ChatPromptTemplate.from_template(CRITIC_FIRST_PROMPT)


def critic_1(
    question: str,
    primary_answer: str,
    edge_case_analysis: str,
    invoke_config: dict[str, Any] | None = None,
):
    chain = prompt | llm
    run_config = invoke_config or {}
    response = chain.invoke(
        {
            "question": question,
            "primary_answer": primary_answer,
            "edge_case_analysis": edge_case_analysis,
        },
        config=run_config,
    )
    out = parse_structured(response.content, Critic1Output, fallback_field="raw_evaluation")
    return out, response
