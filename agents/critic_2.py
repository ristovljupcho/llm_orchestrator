from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from constants import CRITIC_SECOND_PROMPT
from parse_structured import parse_structured
from schemas import Critic2Output

llm = get_groq().bind(temperature=0.2)
prompt = ChatPromptTemplate.from_template(CRITIC_SECOND_PROMPT)


def critic_2(
    question: str,
    primary_answer: str,
    edge_case_analysis: str,
    factual_critic_output: str,
):
    chain = prompt | llm
    response = chain.invoke({
        "question": question,
        "primary_answer": primary_answer,
        "edge_case_analysis": edge_case_analysis,
        "factual_critic_output": factual_critic_output,
    })
    out = parse_structured(response.content, Critic2Output, fallback_field="raw_evaluation")
    return out, response
