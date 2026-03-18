from __future__ import annotations

import os
from dataclasses import dataclass

from langserve import RemoteRunnable


@dataclass(frozen=True)
class RemoteAgentConfig:
    enabled: bool
    expert_url: str
    critic_1_url: str
    critic_2_url: str
    revisioner_url: str
    summarizer_url: str


def load_remote_agent_config() -> RemoteAgentConfig:
    enabled = os.getenv("AGENT_USE_REMOTE", "false").lower() == "true"
    return RemoteAgentConfig(
        enabled=enabled,
        expert_url=os.getenv("AGENT_EXPERT_URL", "http://expert-service:8000/expert"),
        critic_1_url=os.getenv("AGENT_CRITIC_1_URL", "http://critic-1-service:8000/critic-1"),
        critic_2_url=os.getenv("AGENT_CRITIC_2_URL", "http://critic-2-service:8000/critic-2"),
        revisioner_url=os.getenv("AGENT_REVISIONER_URL", "http://revisioner-service:8000/revisioner"),
        summarizer_url=os.getenv("AGENT_SUMMARIZER_URL", "http://summarizer-service:8000/summarizer"),
    )


def get_remote_runnable(url: str) -> RemoteRunnable:
    return RemoteRunnable(url)
