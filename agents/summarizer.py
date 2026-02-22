from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from constants import SUMMARIZER_PROMPT
from langfuse_client import get_trace
from agents.expert import expert
from agents.critic_1 import critic_1
from agents.critic_2 import critic_2
from agents.revisioner import revisioner

# Initialize Groq LLM with the summarizer temperature
llm = get_groq().bind(temperature=0.2)

# Build the prompt template
prompt = ChatPromptTemplate.from_template(SUMMARIZER_PROMPT)


def _summarize_answer(answer: str) -> str:
    """
    Internal helper: Summarizes the final revised answer into a clean, concise response.
    """
    chain = prompt | llm
    response = chain.invoke({"answer": answer})
    return response.content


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
    # Initialize Langfuse trace with input metadata
    trace = get_trace("host_orchestrator_pipeline")
    
    try:
        # Update trace with input question for better observability
        # (This helps you see what question triggered the pipeline in Langfuse UI)
        
        # ------------------------------
        # Step 1: Expert 1 (Technical)
        # ------------------------------
        span1 = trace.span(name="expert_technical")
        span1.update(input={"question": question, "expert_type": "technical"})
        exp1 = expert(question, expert_type="technical")
        span1.update(output=exp1, metadata={"agent": "expert", "type": "technical"})
        span1.end()
        
        # ------------------------------
        # Step 2: Expert 2 (Alternative)
        # ------------------------------
        span2 = trace.span(name="expert_alternative")
        span2.update(input={"question": question, "expert_type": "alternative"})
        exp2 = expert(question, expert_type="alternative")
        span2.update(output=exp2, metadata={"agent": "expert", "type": "alternative"})
        span2.end()
        
        # ------------------------------
        # Step 3: Critic 1
        # ------------------------------
        span3 = trace.span(name="critic_1")
        span3.update(input={"exp1": exp1[:200] + "..." if len(exp1) > 200 else exp1, 
                            "exp2": exp2[:200] + "..." if len(exp2) > 200 else exp2})
        c1 = critic_1(exp1, exp2)
        span3.update(output=c1, metadata={"agent": "critic", "stage": 1})
        span3.end()
        
        # ------------------------------
        # Step 4: Critic 2
        # ------------------------------
        span4 = trace.span(name="critic_2")
        span4.update(input={
            "exp1": exp1[:200] + "..." if len(exp1) > 200 else exp1,
            "exp2": exp2[:200] + "..." if len(exp2) > 200 else exp2,
            "crit1": c1[:200] + "..." if len(c1) > 200 else c1
        })
        c2 = critic_2(exp1, exp2, c1)
        span4.update(output=c2, metadata={"agent": "critic", "stage": 2})
        span4.end()
        
        # ------------------------------
        # Step 5: Revisioner
        # ------------------------------
        span5 = trace.span(name="revisioner")
        span5.update(input={
            "crit1": c1[:200] + "..." if len(c1) > 200 else c1,
            "crit2": c2[:200] + "..." if len(c2) > 200 else c2
        })
        revised = revisioner(c1, c2)
        span5.update(output=revised, metadata={"agent": "revisioner"})
        span5.end()
        
        # ------------------------------
        # Step 6: Summarizer (Final Step)
        # ------------------------------
        span6 = trace.span(name="summarizer")
        span6.update(input={"revised_answer": revised[:200] + "..." if len(revised) > 200 else revised})
        summary = _summarize_answer(revised)
        span6.update(output=summary, metadata={"agent": "summarizer", "final_step": True})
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
