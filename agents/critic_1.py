from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from constants import CRITIC_FIRST_PROMPT

# Initialize Groq LLM once
llm = get_groq()

# Build prompt template (LC 0.3 syntax is still compatible)
prompt = ChatPromptTemplate.from_template(CRITIC_FIRST_PROMPT)


def critic_1(exp1: str, exp2: str) -> str:
    """
    Evaluate two expert answers using Groq LLM.
    Returns the critique as a string.
    """
    chain = prompt | llm
    response = chain.invoke({"exp1": exp1, "exp2": exp2})

    # LangChain 0.3 returns RunnableResult with .content
    return response.content
