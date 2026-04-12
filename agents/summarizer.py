from __future__ import annotations

from typing import Any

from langchain_core.prompts import ChatPromptTemplate

from agents.critic_1 import critic_1
from agents.critic_2 import critic_2
from agents.expert import expert
from agents.remote_agents import get_remote_runnable, load_remote_agent_config
from agents.revisioner import revisioner
from core.constants import SUMMARIZER_PROMPT
from core.langfuse_client import (
    build_langchain_invoke_config,
    get_langchain_callback_handler,
    get_trace,
)
from llm_providers.groq import get_groq
from core.parse_structured import parse_structured
from core.schemas import RevisionerOutput, SummarizerOutput

llm = get_groq().bind(temperature=0.2)
prompt = ChatPromptTemplate.from_template(SUMMARIZER_PROMPT)


def summarize_revised_answer(
    revised_answer: str,
    invoke_config: dict[str, Any] | None = None,
) -> SummarizerOutput:
    chain = prompt | llm
    run_config = invoke_config or {}
    response = chain.invoke({"answer": revised_answer}, config=run_config)
    return parse_structured(response.content, SummarizerOutput, fallback_field="summary")


def _summarize_answer(
    revised: RevisionerOutput,
    invoke_config: dict[str, Any] | None = None,
):
    out = summarize_revised_answer(
        revised.revised_answer or revised.to_prompt_string(),
        invoke_config=invoke_config,
    )
    return out


def _run_remote_pipeline(question: str, invoke_config: dict[str, Any] | None) -> dict[str, str]:
    cfg = load_remote_agent_config()
    run_config = invoke_config or {}

    exp1 = get_remote_runnable(cfg.expert_url).invoke(
        {"question": question, "expert_type": "technical"},
        config=run_config,
    )
    exp1_text = exp1["output_text"]

    exp2 = get_remote_runnable(cfg.expert_url).invoke(
        {
            "question": question,
            "expert_type": "alternative",
            "primary_answer": exp1.get("primary_answer", ""),
        },
        config=run_config,
    )
    exp2_text = exp2["output_text"]

    c1 = get_remote_runnable(cfg.critic_1_url).invoke(
        {
            "question": question,
            "primary_answer": exp1_text,
            "edge_case_analysis": exp2_text,
        },
        config=run_config,
    )
    c1_text = c1["output_text"]

    c2 = get_remote_runnable(cfg.critic_2_url).invoke(
        {
            "question": question,
            "primary_answer": exp1_text,
            "edge_case_analysis": exp2_text,
            "factual_critic_output": c1_text,
        },
        config=run_config,
    )
    c2_text = c2["output_text"]

    revised = get_remote_runnable(cfg.revisioner_url).invoke(
        {
            "question": question,
            "primary_answer": exp1_text,
            "edge_case_analysis": exp2_text,
            "factual_critic_output": c1_text,
            "completeness_critic_output": c2_text,
        },
        config=run_config,
    )
    revised_text = revised["revised_answer"]

    summary = get_remote_runnable(cfg.summarizer_url).invoke(
        {"revised_answer": revised_text},
        config=run_config,
    )
    summary_text = summary["summary"]

    return {
        "expert_technical": exp1_text,
        "expert_alternative": exp2_text,
        "critic_1": c1_text,
        "critic_2": c2_text,
        "revised_answer": revised_text,
        "summary": summary_text,
    }


def summarizer(question: str) -> dict:
    """
    Host orchestrator: manages data flow across all agent stages.

    Supports two modes:
    - Local in-process agents (default)
    - Remote containerized agent services (AGENT_USE_REMOTE=true)
    """
    trace = get_trace("host_orchestrator_pipeline")
    lf_handler = get_langchain_callback_handler()
    invoke_config = build_langchain_invoke_config(trace, lf_handler)

    try:
        cfg = load_remote_agent_config()
        if cfg.enabled:
            outputs = _run_remote_pipeline(question, invoke_config=invoke_config)
        else:
            exp1, _ = expert(question, expert_type="technical", invoke_config=invoke_config)
            exp2, _ = expert(
                question,
                expert_type="alternative",
                primary_answer=exp1.primary_answer,
                invoke_config=invoke_config,
            )

            c1, _ = critic_1(
                question,
                exp1.to_prompt_string(),
                exp2.to_prompt_string(),
                invoke_config=invoke_config,
            )
            c2, _ = critic_2(
                question,
                exp1.to_prompt_string(),
                exp2.to_prompt_string(),
                c1.to_prompt_string(),
                invoke_config=invoke_config,
            )

            revised, _ = revisioner(
                question,
                exp1.to_prompt_string(),
                exp2.to_prompt_string(),
                c1.to_prompt_string(),
                c2.to_prompt_string(),
                invoke_config=invoke_config,
            )
            summary_out = _summarize_answer(revised, invoke_config=invoke_config)
            outputs = {
                "expert_technical": exp1.to_prompt_string(),
                "expert_alternative": exp2.to_prompt_string(),
                "critic_1": c1.to_prompt_string(),
                "critic_2": c2.to_prompt_string(),
                "revised_answer": revised.revised_answer,
                "summary": summary_out.summary,
            }
    finally:
        trace.end()

    trace_id = getattr(trace, "trace_id", None)
    return {**outputs, "trace_id": trace_id}
