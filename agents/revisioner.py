from langchain_core.prompts import ChatPromptTemplate
from llm_providers.deepseek import get_deepseek
from constants import REVISIONER_PROMPT

llm = get_deepseek(temperature=0.3)

prompt = ChatPromptTemplate.from_template(REVISIONER_PROMPT)

def revisioner(crit1: str, crit2: str):
    return (prompt | llm).invoke({
        "crit1": crit1,
        "crit2": crit2
    }).content
