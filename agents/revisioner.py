from __future__ import annotations

from typing import Any

from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from core.constants import REVISIONER_PROMPT
from core.parse_structured import parse_structured
from core.schemas import RevisionerOutput

llm = get_groq().bind(temperature=0.3)
prompt = ChatPromptTemplate.from_template(REVISIONER_PROMPT)


def revisioner(
    question: str,
    primary_answer: str,
    edge_case_analysis: str,
    factual_critic_output: str,
    completeness_critic_output: str,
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
            "completeness_critic_output": completeness_critic_output,
        },
        config=run_config,
    )
    out = parse_structured(response.content, RevisionerOutput, fallback_field="revised_answer")
    return out, response
