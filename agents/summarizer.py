from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from constants import SUMMARIZER_PROMPT
from langfuse_client import get_trace
from parse_structured import parse_structured
from schemas import RevisionerOutput, SummarizerOutput
from agents.expert import expert
from agents.critic_1 import critic_1
from agents.critic_2 import critic_2
from agents.revisioner import revisioner

llm = get_groq().bind(temperature=0.2)
prompt = ChatPromptTemplate.from_template(SUMMARIZER_PROMPT)


def _summarize_answer(revised: RevisionerOutput):
    chain = prompt | llm
    response = chain.invoke({"answer": revised.revised_answer or revised.to_prompt_string()})
    out = parse_structured(response.content, SummarizerOutput, fallback_field="summary")
    return out, response


def summarizer(question: str) -> dict:
    """
    Host orchestrator: Manages the flow of data and coordinates all agents.
    
    Orchestrates the full multi-agent pipeline:
    Expert 1 → Expert 2 → Critic 1 → Critic 2 → Revisioner → Summarizer
    
    Args:
        question: The user's question to process through the pipeline
        
    Returns:
        Dictionary containing all intermediate outputs and final summary:
        {
            "expert_technical": str,
            "expert_alternative": str,
            "critic_1": str,
            "critic_2": str,
            "revised_answer": str,
            "summary": str
        }
    """
    trace = get_trace("host_orchestrator_pipeline")
    # Langfuse: one trace per request; each span = one agent. update() sends input/output (truncated) to Langfuse UI for debugging and latency.

    try:
        span1 = trace.span(name="expert_technical")
        span1.update(input={"question": question, "expert_type": "technical"})
        exp1, _ = expert(question, expert_type="technical")
        s1 = exp1.to_prompt_string()
        span1.update(output=s1[:500] + "..." if len(s1) > 500 else s1, metadata={"agent": "expert", "type": "technical"})
        span1.end()

        span2 = trace.span(name="expert_alternative")
        span2.update(input={"question": question, "primary_answer": exp1.primary_answer[:200] + "..."})
        exp2, _ = expert(question, expert_type="alternative", primary_answer=exp1.primary_answer)
        s2 = exp2.to_prompt_string()
        span2.update(output=s2[:500] + "..." if len(s2) > 500 else s2, metadata={"agent": "expert", "type": "alternative"})
        span2.end()

        span3 = trace.span(name="critic_1")
        span3.update(input={"primary_answer": exp1.primary_answer[:200], "edge_case_analysis": s2[:200]})
        c1, _ = critic_1(question, exp1.to_prompt_string(), exp2.to_prompt_string())
        s3 = c1.to_prompt_string()
        span3.update(output=s3[:500] + "..." if len(s3) > 500 else s3, metadata={"agent": "critic", "stage": 1})
        span3.end()

        span4 = trace.span(name="critic_2")
        span4.update(input={"primary_answer": exp1.primary_answer[:200], "edge_case_analysis": s2[:200], "factual_critic": s3[:200]})
        c2, _ = critic_2(question, exp1.to_prompt_string(), exp2.to_prompt_string(), c1.to_prompt_string())
        s4 = c2.to_prompt_string()
        span4.update(output=s4[:500] + "..." if len(s4) > 500 else s4, metadata={"agent": "critic", "stage": 2})
        span4.end()

        span5 = trace.span(name="revisioner")
        span5.update(input={"crit1": s3[:200], "crit2": s4[:200]})
        revised, _ = revisioner(question, exp1.to_prompt_string(), exp2.to_prompt_string(), c1.to_prompt_string(), c2.to_prompt_string())
        s5 = revised.revised_answer
        span5.update(output=s5[:500] + "..." if len(s5) > 500 else s5, metadata={"agent": "revisioner"})
        span5.end()

        span6 = trace.span(name="summarizer")
        span6.update(input={"revised_answer": s5[:200] + "..." if len(s5) > 200 else s5})
        summary_out, _ = _summarize_answer(revised)
        span6.update(output=summary_out.summary, metadata={"agent": "summarizer", "final_step": True})
        span6.end()

    finally:
        trace.end()

    return {
        "expert_technical": exp1.to_prompt_string(),
        "expert_alternative": exp2.to_prompt_string(),
        "critic_1": c1.to_prompt_string(),
        "critic_2": c2.to_prompt_string(),
        "revised_answer": revised.revised_answer,
        "summary": summary_out.summary
    }
