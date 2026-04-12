import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class LLMConfig:
    groq_api_key: str
    groq_model: str = "llama-3.1-8b-instant"


@dataclass
class LangFuseConfig:
    """Optional Langfuse tracing: when enabled, pipeline runs are sent as traces for observability."""
    enabled: bool = False
    secret_key: str | None = None
    public_key: str | None = None
    host: str | None = None
    project_id: str | None = None  # optional; used to build trace URLs for frontend links


@dataclass
class AppConfig:
    llm: LLMConfig
    langfuse: LangFuseConfig


def load_config() -> AppConfig:
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        raise ValueError("GROQ_API_KEY is missing from environment!")

    groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    lf_enabled = os.getenv("LANGFUSE_ENABLED", "false").lower() == "true"

    lf_secret = os.getenv("LANGFUSE_SECRET_KEY")
    lf_public = os.getenv("LANGFUSE_PUBLIC_KEY")
    lf_host = os.getenv("LANGFUSE_HOST") or os.getenv("LANGFUSE_BASE_URL", "https://cloud.langfuse.com")
    lf_project_id = os.getenv("LANGFUSE_PROJECT_ID")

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
            project_id=lf_project_id,
        ),
    )
