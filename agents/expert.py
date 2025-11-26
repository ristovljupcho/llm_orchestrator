from langchain_core.prompts import ChatPromptTemplate
from constants import EXPERT_CONFIG
from llm_providers.groq import get_groq


def expert(question: str, expert_type: str) -> str:
    """
    Run an expert agent using a Groq LLM model defined in EXPERT_CONFIG.
    """

    config = EXPERT_CONFIG[expert_type]

    # Allow expert type to define a model override
    custom_model = config.get("model")
    temperature = config.get("temperature", 0.5)
    prompt_template = config["prompt_template"]

    # Initialize Groq LLM with custom settings
    llm = get_groq().bind(
        model=custom_model if custom_model else None,
        temperature=temperature
    )

    prompt = ChatPromptTemplate.from_template(prompt_template)
    chain = prompt | llm

    response = chain.invoke({"question": question})
    return response.content
