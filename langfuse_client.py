from __future__ import annotations

"""
Langfuse: LLM observability. When enabled, each pipeline run is sent as a trace
with one span per agent (input/output). Used to debug runs and inspect latency in the Langfuse UI.
"""
from dataclasses import dataclass
from typing import Optional

from langfuse import Langfuse
from langfuse.types import TraceContext

from config import load_config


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


# No-op span/trace when Langfuse is disabled, so pipeline code can always call get_trace().span().update().end() safely.
class NullSpan:
    def __init__(self, *args, **kwargs):
        pass

    def update(self, *args, **kwargs):
        return self

    def end(self, *args, **kwargs):
        pass


class NullTrace:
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

    def span(self, name: str):
        if not self._trace_context:
            return NullSpan()
        return self.client.start_span(trace_context=self._trace_context, name=name)

    def end(self):
        if self._root_span:
            self._root_span.end()
            self._root_span = None


def get_trace(name: str):
    """One trace per pipeline run. Spans created from it map to each agent step for Langfuse UI."""
    if langfuse:
        try:
            return LangfuseTraceWrapper(client=langfuse, name=name)
        except Exception:
            return NullTrace()
    return NullTrace()
