from langchain_core.prompts import ChatPromptTemplate
from constants import EXPERT_CONFIG
from llm_providers.deepseek import get_deepseek

def expert(question: str, expert_type: str):
    config = EXPERT_CONFIG[expert_type]

    llm = get_deepseek(
        model=config["model"],
        temperature=0.5
    )

    prompt = ChatPromptTemplate.from_template(config["prompt_template"])
    chain = prompt | llm

    return chain.invoke({"question": question}).content
