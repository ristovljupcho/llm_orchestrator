from langchain_core.prompts import ChatPromptTemplate
from llm_providers.deepseek import get_deepseek
from constants import SUMMARIZER_PROMPT

llm = get_deepseek(temperature=0.2)

prompt = ChatPromptTemplate.from_template(SUMMARIZER_PROMPT)

def summarizer(answer: str):
    return (prompt | llm).invoke({"answer": answer}).content
