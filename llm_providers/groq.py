from langchain_groq import ChatGroq
from core.config import load_config


def get_groq(model: str = None, temperature: float = 0.3):
    """
    Returns a configured Groq LLM client.

    Parameters:
        model (str): Override model name. If None, use default from config.
        temperature (float): Sampling temperature.
    """

    cfg = load_config().llm

    return ChatGroq(
        api_key=cfg.groq_api_key,
        model=model if model else cfg.groq_model,
        temperature=temperature,
        max_tokens=2048,
    )
