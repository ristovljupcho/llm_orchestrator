from langchain_core.prompts import ChatPromptTemplate
from constants import EXPERT_CONFIG
from llm_providers.groq import get_groq
from parse_structured import parse_structured
from schemas import Expert1Output, Expert2Output


def expert(question: str, expert_type: str, primary_answer: str | None = None):
    config = EXPERT_CONFIG[expert_type]
    custom_model = config.get("model")
    temperature = config.get("temperature", 0.5)
    prompt_template = config["prompt_template"]

    llm = get_groq().bind(
        model=custom_model if custom_model else None,
        temperature=temperature,
    )
    prompt = ChatPromptTemplate.from_template(prompt_template)
    chain = prompt | llm

    if primary_answer is not None:
        response = chain.invoke({"question": question, "primary_answer": primary_answer})
    else:
        response = chain.invoke({"question": question})

    if expert_type == "technical":
        out = parse_structured(response.content, Expert1Output, fallback_field="primary_answer")
        return out, response
    out = parse_structured(response.content, Expert2Output, fallback_field="raw_analysis")
    return out, response
