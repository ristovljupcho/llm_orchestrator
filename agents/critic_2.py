from langchain_core.prompts import ChatPromptTemplate
from llm_providers.deepseek import get_deepseek
from constants import CRITIC_SECOND_PROMPT

llm = get_deepseek(temperature=0.0)

prompt = ChatPromptTemplate.from_template(CRITIC_SECOND_PROMPT)

def critic_2(exp1: str, exp2: str, crit1: str):
    return (prompt | llm).invoke({
        "exp1": exp1,
        "exp2": exp2,
        "crit1": crit1
    }).content
