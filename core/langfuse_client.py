from __future__ import annotations

"""
Langfuse: LLM observability. When enabled, each pipeline run is sent as a trace.
- Manual spans per agent (input/output) for high-level steps.
- LangChain CallbackHandler on every LLM invoke for full logging: tokens, latency, model, response.
"""
from dataclasses import dataclass
from typing import Any, Optional

from langfuse import Langfuse
from langfuse.types import TraceContext

from core.config import load_config


app_config = load_config()
lf_cfg = app_config.langfuse

if lf_cfg.enabled and lf_cfg.public_key and lf_cfg.secret_key:
    langfuse = Langfuse(
        public_key=lf_cfg.public_key,
        secret_key=lf_cfg.secret_key,
        host=lf_cfg.host,
    )
else:
    langfuse = None

# Lazy import so LangChain is only required when Langfuse is enabled
_callback_handler_class = None


def _get_callback_handler_class():
    global _callback_handler_class
    if _callback_handler_class is None:
        try:
            from langfuse.langchain import CallbackHandler as _Handler
            _callback_handler_class = _Handler
        except ImportError:
            _callback_handler_class = False
    return _callback_handler_class if _callback_handler_class else None


# No-op span/trace when Langfuse is disabled, so pipeline code can always call get_trace().span().update().end() safely.
class NullSpan:
    def __init__(self, *args, **kwargs):
        pass

    def update(self, *args, **kwargs):
        return self

    def end(self, *args, **kwargs):
        pass


class NullTrace:
    trace_id = None

    def __init__(self, *args, **kwargs):
        pass

    def span(self, *args, **kwargs):
        return NullSpan()

    def end(self, *args, **kwargs):
        pass


@dataclass
class LangfuseTraceWrapper:
    client: Langfuse
    name: str
    _root_span: Optional[object] = None
    _trace_context: Optional[TraceContext] = None

    def __post_init__(self):
        self._root_span = self.client.start_span(name=self.name)
        self._trace_context = {"trace_id": self._root_span.trace_id}
        self._root_span.update_trace(name=self.name)

    @property
    def trace_id(self) -> Optional[str]:
        if self._trace_context:
            return self._trace_context.get("trace_id")
        return None

    def span(self, name: str):
        if not self._trace_context:
            return NullSpan()
        return self.client.start_span(trace_context=self._trace_context, name=name)

    def end(self):
        if self._root_span:
            self._root_span.end()
            self._root_span = None


def get_trace(name: str):
    """One trace per pipeline run. Spans map to each agent step; LLM generations are attached via CallbackHandler."""
    if langfuse:
        try:
            return LangfuseTraceWrapper(client=langfuse, name=name)
        except Exception:
            return NullTrace()
    return NullTrace()


def get_langchain_callback_handler():
    """Return a LangChain CallbackHandler when Langfuse is enabled, else None.
    Pass this and trace.trace_id into chain.invoke config so all LLM calls (tokens, latency, response) log to the same trace.
    """
    if not langfuse:
        return None
    cls = _get_callback_handler_class()
    if not cls:
        return None
    try:
        return cls()
    except Exception:
        return None


def build_langchain_invoke_config(trace: Any, handler: Any) -> dict:
    """Build config for chain.invoke so LangChain LLM calls are logged to the given trace (tokens, latency, generations)."""
    if not handler:
        return {}
    trace_id = getattr(trace, "trace_id", None)
    if not trace_id:
        return {"callbacks": [handler]}
    return {
        "callbacks": [handler],
        "metadata": {"langfuse_trace_id": trace_id},
    }


def get_trace_url(trace_id: str) -> str | None:
    """Build the Langfuse trace URL for the given trace_id (for frontend 'View in Langfuse' links)."""
    if not trace_id or not lf_cfg.host:
        return None
    host = (lf_cfg.host or "").rstrip("/")
    if getattr(lf_cfg, "project_id", None):
        return f"{host}/project/{lf_cfg.project_id}/traces/{trace_id}"
    return f"{host}/traces/{trace_id}"


def get_project_url() -> str | None:
    """Build the Langfuse project URL for navbar shortcuts."""
    if not lf_cfg.host or not getattr(lf_cfg, "project_id", None):
        return None
    host = (lf_cfg.host or "").rstrip("/")
    return f"{host}/project/{lf_cfg.project_id}"
