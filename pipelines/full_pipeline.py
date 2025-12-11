from langfuse_client import get_trace
from agents.expert import expert
from agents.critic_1 import critic_1
from agents.critic_2 import critic_2
from agents.revisioner import revisioner
from agents.summarizer import summarizer


def run_full_pipeline(question: str):
    """
    Orchestrates the full multi-agent Groq pipeline:
    Expert → Critic 1 → Critic 2 → Revisioner → Summarizer
    """

    trace = get_trace("full_groq_pipeline")

    try:
        # ------------------------------
        # Expert 1
        # ------------------------------
        span1 = trace.span(name="expert_technical")
        exp1 = expert(question, expert_type="technical")
        span1.update(output=exp1)
        span1.end()

        # ------------------------------
        # Expert 2
        # ------------------------------
        span2 = trace.span(name="expert_alternative")
        exp2 = expert(question, expert_type="alternative")
        span2.update(output=exp2)
        span2.end()

        # ------------------------------
        # Critic 1
        # ------------------------------
        span3 = trace.span(name="critic_1")
        c1 = critic_1(exp1, exp2)
        span3.update(output=c1)
        span3.end()

        # ------------------------------
        # Critic 2
        # ------------------------------
        span4 = trace.span(name="critic_2")
        c2 = critic_2(exp1, exp2, c1)
        span4.update(output=c2)
        span4.end()

        # ------------------------------
        # Revisioner
        # ------------------------------
        span5 = trace.span(name="revisioner")
        revised = revisioner(c1, c2)
        span5.update(output=revised)
        span5.end()

        # ------------------------------
        # Summarizer
        # ------------------------------
        span6 = trace.span(name="summarizer")
        summary = summarizer(revised)
        span6.update(output=summary)
        span6.end()

    finally:
        trace.end()

    return {
        "expert_technical": exp1,
        "expert_alternative": exp2,
        "critic_1": c1,
        "critic_2": c2,
        "revised_answer": revised,
        "summary": summary
    }
