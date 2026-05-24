"""Utility functions for AI Doctor."""

import json


def safe_js_string(s: str) -> str:
    """Safely serialize a Python string into a JS string literal.

    Uses json.dumps which handles all escape sequences correctly,
    preventing injection attacks through question text.
    """
    return json.dumps(s)


def truncate(text: str, max_len: int = 5000, suffix: str = "...") -> str:
    """Truncate text to max_len characters, preserving sentence boundaries."""
    if not text or len(text) <= max_len:
        return text
    # Try to cut at a sentence boundary
    truncated = text[:max_len]
    last_period = max(truncated.rfind("."), truncated.rfind("。"), truncated.rfind("\n"))
    if last_period > max_len * 0.8:
        return truncated[: last_period + 1]
    return truncated + suffix


def clean_response(text: str, site_name: str = "") -> str:
    """Remove common UI artifacts from extracted AI responses."""
    if not text:
        return text

    # Footer markers to strip
    footers = [
        "Sonnet", "Claude is AI", "Write a message",
        "内容由 AI 生成", "给 DeepSeek 发送消息",
        "Stop generating", "Regenerate",
    ]
    cleaned = text
    for footer in footers:
        idx = cleaned.rfind(footer)
        if idx > len(cleaned) * 0.7:  # Only strip if near the end
            cleaned = cleaned[:idx].strip()

    return cleaned
