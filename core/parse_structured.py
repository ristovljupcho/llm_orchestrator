import json
import re
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def extract_json(text: str) -> str | None:
    text = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    try:
        start = text.index("{")
        depth = 0
        for i, c in enumerate(text[start:], start=start):
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return text[start : i + 1]
    except (ValueError, IndexError):
        pass
    return text if text.strip().startswith("{") else None


def _normalize_json_candidate(raw: str) -> str:
    s = raw.strip()
    # Normalize “smart quotes” to plain quotes.
    s = s.replace("\u201c", '"').replace("\u201d", '"').replace("\u2018", "'").replace("\u2019", "'")
    # Some model outputs accidentally emit keys like ""primary_answer":
    s = re.sub(r'""([A-Za-z0-9_]+)"\s*:', r'"\1":', s)
    # Repair a common malformed opener: "[" followed by object content and closing "}".
    if s.startswith("[") and s.endswith("}"):
        s = "{" + s[1:]
    # Remove trailing commas that break strict JSON parsing.
    s = re.sub(r",\s*([}\]])", r"\1", s)
    return s


def _parse_json_object(raw: str) -> dict | None:
    candidates = [raw, _normalize_json_candidate(raw)]
    for candidate in candidates:
        try:
            data = json.loads(candidate)
            if isinstance(data, dict):
                return data
            if isinstance(data, list) and len(data) == 1 and isinstance(data[0], dict):
                return data[0]
        except (json.JSONDecodeError, TypeError):
            continue
    return None


def parse_structured(raw: str, model_class: type[T], fallback_field: str = "primary_answer") -> T:
    json_str = extract_json(raw)
    if json_str:
        data = _parse_json_object(json_str)
        if isinstance(data, dict):
            for k, v in data.items():
                if v is None and k != "completeness_score":
                    data[k] = [] if k in (
                        "assumptions", "edge_cases", "limitations", "alternative_approaches",
                        "correctness_issues", "unsupported_claims", "technical_errors",
                        "missing_information", "structure_problems", "suggested_improvements",
                        "changes_made", "key_points"
                    ) else ""
                elif isinstance(v, list) and None in v:
                    data[k] = [x for x in v if x is not None]
            try:
                return model_class.model_validate(data)
            except Exception:
                pass
    return model_class.model_validate({fallback_field: raw})
