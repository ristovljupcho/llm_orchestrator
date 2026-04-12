from __future__ import annotations

from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from core.constants import CRITIC_SECOND_PROMPT
from core.parse_structured import parse_structured
from core.schemas import Critic2Output

llm = get_groq().bind(temperature=0.2)
prompt = ChatPromptTemplate.from_template(CRITIC_SECOND_PROMPT)


def critic_2(
    question: str,
    primary_answer: str,
    edge_case_analysis: str,
    factual_critic_output: str,
    invoke_config: dict[str, Any] | None = None,
):
    chain = prompt | llm
    run_config = invoke_config or {}
    response = chain.invoke(
        {
            "question": question,
            "primary_answer": primary_answer,
            "edge_case_analysis": edge_case_analysis,
            "factual_critic_output": factual_critic_output,
        },
        config=run_config,
    )
    out = parse_structured(response.content, Critic2Output, fallback_field="raw_evaluation")
    return out, response
