from agents.summarizer import summarizer


def run_full_pipeline(question: str):
    """
    Runs the full multi-agent Groq pipeline via the host orchestrator.
    
    The host orchestrator (summarizer) manages the flow:
    Expert → Critic 1 → Critic 2 → Revisioner → Summarizer
    """
    return summarizer(question)
