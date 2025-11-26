from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from constants import REVISIONER_PROMPT

# Initialize Groq LLM
llm = get_groq().bind(temperature=0.3)

# Prompt template
prompt = ChatPromptTemplate.from_template(REVISIONER_PROMPT)


def revisioner(crit1: str, crit2: str) -> str:
    """
    Revisioner agent: combines the output of both critics
    into a revised and improved critique.
    """
    chain = prompt | llm
    response = chain.invoke({
        "crit1": crit1,
        "crit2": crit2
    })

    return response.content
