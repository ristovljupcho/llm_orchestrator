from langfuse import Langfuse
from config import load_config


# Load app configuration (including LangFuse settings)
app_config = load_config()
lf_cfg = app_config.langfuse


# If tracing is enabled → initialize LangFuse
if lf_cfg.enabled and lf_cfg.public_key and lf_cfg.secret_key:
    langfuse = Langfuse(
        public_key=lf_cfg.public_key,
        secret_key=lf_cfg.secret_key,
        host=lf_cfg.host,
    )
else:
    langfuse = None


# Fallback no-op objects when LangFuse is disabled
class NullSpan:
    def __init__(self, *args, **kwargs): pass
    def end(self, *args, **kwargs): pass

class NullTrace:
    def __init__(self, *args, **kwargs): pass
    def span(self, *args, **kwargs): return NullSpan()
    def end(self, *args, **kwargs): pass


def get_trace(name: str):
    """
    Returns a real LangFuse trace if enabled,
    otherwise returns a safe no-op trace.
    """
    if langfuse:
        return langfuse.trace(name=name)
    return NullTrace()
