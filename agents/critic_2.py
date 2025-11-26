from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from constants import CRITIC_SECOND_PROMPT

# Initialize Groq model
llm = get_groq()

# Prompt template
prompt = ChatPromptTemplate.from_template(CRITIC_SECOND_PROMPT)


def critic_2(exp1: str, exp2: str, crit1: str) -> str:
    """
    Second critic agent: takes expert outputs and first critic feedback.
    Returns refined critique as string.
    """
    chain = prompt | llm
    response = chain.invoke({
        "exp1": exp1,
        "exp2": exp2,
        "crit1": crit1
    })

    return response.content
