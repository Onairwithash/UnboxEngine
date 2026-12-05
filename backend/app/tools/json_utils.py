"""Helpers for pulling structured data out of free-form LLM output.

Local models frequently wrap JSON in markdown fences, prepend commentary, or
leave trailing commas. :func:`extract_json` tolerates all of these.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

_FENCE_RE = re.compile(r"```(?:json|JSON)?\s*(.*?)```", re.DOTALL)
_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")
_PRICE_RE = re.compile(r"(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?")


def _find_balanced(text: str, start: int) -> Optional[str]:
    """Return the balanced {...} or [...] block that begins at ``start``."""
    opener = text[start]
    closer = "}" if opener == "{" else "]"
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == opener:
            depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def _try_load(candidate: str) -> Any:
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass
    cleaned = _TRAILING_COMMA_RE.sub(r"\1", candidate)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return None


def extract_json(text: Optional[str]) -> Any:
    """Extract the first JSON object or array found in ``text``.

    Returns ``None`` if nothing parseable is found.
    """
    if not text:
        return None

    candidates: list[str] = [m.group(1).strip() for m in _FENCE_RE.finditer(text)]
    candidates.append(text.strip())

    for candidate in candidates:
        parsed = _try_load(candidate)
        if parsed is not None:
            return parsed
        for idx, ch in enumerate(candidate):
            if ch in "{[":
                block = _find_balanced(candidate, idx)
                if block:
                    parsed = _try_load(block)
                    if parsed is not None:
                        return parsed
    return None


def parse_price(value: Any) -> Optional[float]:
    """Convert values like ``"$1,299.99"``, ``"199"`` or ``199.5`` into a float."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if value >= 0 else None
    match = _PRICE_RE.search(str(value))
    if not match:
        return None
    whole = match.group(1).replace(",", "")
    cents = match.group(2) or "0"
    try:
        return float(f"{whole}.{cents}")
    except ValueError:
        return None


def format_price(value: Optional[float]) -> str:
    """Format a float price as ``$1,234.56`` (or ``"N/A"``)."""
    if value is None:
        return "N/A"
    return f"${value:,.2f}"


def parse_float(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"\d+(?:\.\d+)?", str(value))
    return float(match.group(0)) if match else None


def parse_int(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    text = str(value).strip().lower().replace(",", "")
    match = re.search(r"(\d+(?:\.\d+)?)\s*([km])?", text)
    if not match:
        return None
    number = float(match.group(1))
    suffix = match.group(2)
    if suffix == "k":
        number *= 1_000
    elif suffix == "m":
        number *= 1_000_000
    return int(number)
