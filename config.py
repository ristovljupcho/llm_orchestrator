import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()  # Load .env file automatically


# -----------------------------
# LLM CONFIG
# -----------------------------
@dataclass
class LLMConfig:
    groq_api_key: str
    groq_model: str = "llama-3.1-8b-instant"  # default model


# -----------------------------
# LANGFUSE CONFIG
# -----------------------------
@dataclass
class LangFuseConfig:
    enabled: bool = False
    secret_key: str | None = None
    public_key: str | None = None
    host: str | None = None


# -----------------------------
# APP CONFIG
# -----------------------------
@dataclass
class AppConfig:
    llm: LLMConfig
    langfuse: LangFuseConfig


# -----------------------------
# LOAD CONFIG FROM ENV
# -----------------------------
def load_config() -> AppConfig:
    # --- Groq ---
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        raise ValueError("GROQ_API_KEY is missing from environment!")

    groq_model = os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")

    # --- LangFuse ---
    lf_enabled = os.getenv("LANGFUSE_ENABLED", "false").lower() == "true"

    lf_secret = os.getenv("LANGFUSE_SECRET_KEY")
    lf_public = os.getenv("LANGFUSE_PUBLIC_KEY")
    lf_host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")

    return AppConfig(
        llm=LLMConfig(
            groq_api_key=groq_api_key,
            groq_model=groq_model,
        ),
        langfuse=LangFuseConfig(
            enabled=lf_enabled,
            secret_key=lf_secret,
            public_key=lf_public,
            host=lf_host,
        ),
    )
