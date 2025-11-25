from langchain_core.prompts import ChatPromptTemplate
from llm_providers.deepseek import get_deepseek
from constants import CRITIC_FIRST_PROMPT

llm = get_deepseek(temperature=0.0)

prompt = ChatPromptTemplate.from_template(CRITIC_FIRST_PROMPT)

def critic_1(exp1: str, exp2: str):
    return (prompt | llm).invoke({"exp1": exp1, "exp2": exp2}).content
