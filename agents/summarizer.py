from langchain_core.prompts import ChatPromptTemplate
from llm_providers.groq import get_groq
from constants import SUMMARIZER_PROMPT

# Initialize Groq LLM with the summarizer temperature
llm = get_groq().bind(temperature=0.2)

# Build the prompt template
prompt = ChatPromptTemplate.from_template(SUMMARIZER_PROMPT)


def summarizer(answer: str) -> str:
    """
    Summarizes the final revised answer into a clean, concise response.
    """
    chain = prompt | llm
    response = chain.invoke({"answer": answer})

    return response.content
