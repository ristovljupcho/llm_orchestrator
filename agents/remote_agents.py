from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any
from urllib import error, request


@dataclass(frozen=True)
class RemoteAgentConfig:
    enabled: bool
    expert_url: str
    critic_1_url: str
    critic_2_url: str
    revisioner_url: str
    summarizer_url: str
    timeout_seconds: float


def load_remote_agent_config() -> RemoteAgentConfig:
    enabled = os.getenv("AGENT_USE_REMOTE", "false").lower() == "true"
    return RemoteAgentConfig(
        enabled=enabled,
        expert_url=os.getenv("AGENT_EXPERT_URL", "http://expert-service:8000/invoke"),
        critic_1_url=os.getenv("AGENT_CRITIC_1_URL", "http://critic-1-service:8000/invoke"),
        critic_2_url=os.getenv("AGENT_CRITIC_2_URL", "http://critic-2-service:8000/invoke"),
        revisioner_url=os.getenv("AGENT_REVISIONER_URL", "http://revisioner-service:8000/invoke"),
        summarizer_url=os.getenv("AGENT_SUMMARIZER_URL", "http://summarizer-service:8000/invoke"),
        timeout_seconds=float(os.getenv("AGENT_REMOTE_TIMEOUT_SECONDS", "120")),
    )


class RemoteAgentError(RuntimeError):
    pass


def post_json(url: str, payload: dict[str, Any], timeout_seconds: float) -> dict[str, Any]:
    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=timeout_seconds) as resp:
            body = resp.read().decode("utf-8")
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RemoteAgentError(f"{url} returned HTTP {exc.code}: {detail}") from exc
    except error.URLError as exc:
        raise RemoteAgentError(f"Could not reach {url}: {exc.reason}") from exc

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise RemoteAgentError(f"Invalid JSON returned by {url}: {body[:300]}") from exc

    if not isinstance(parsed, dict):
        raise RemoteAgentError(f"Unexpected payload from {url}: expected object")
    return parsed
