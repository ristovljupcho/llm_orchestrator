import os
from langchain_openai import ChatOpenAI

def get_deepseek(model: str = "deepseek-chat", temperature: float = 0.5):
    return ChatOpenAI(
        model=model,
        openai_api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url=os.getenv("DEEPSEEK_API_BASE", "https://api.deepseek.com/v1"),
        temperature=temperature,
        max_tokens=None
    )
