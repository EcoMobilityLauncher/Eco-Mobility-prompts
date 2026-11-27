"""
Optional Meshy adapter — formats prompts for Meshy-style generation.
Does not call any network API. Pure offline formatting helper.
"""

from __future__ import annotations
from typing import Any, Dict, List


def format_for_meshy(result: Dict[str, Any], style_hints: List[str] | None = None) -> Dict[str, Any]:
    """
    Return a payload suitable for pasting into Meshy or similar tools.
    No network calls. No credentials.
    """
    style_hints = style_hints or []
    prompt = result.get("prompt", "")
    if style_hints:
        prompt = prompt + " " + " ".join(style_hints)

    return {
        "provider": "meshy",
        "prompt": prompt,
        "package_id": result.get("package_id"),
        "suggested_settings": {
            "mode": "text-to-3d",
            "quality": "high",
            "note": "User controls all Meshy account settings. This adapter only formats text.",
        },
        "warnings": result.get("warnings", []),
        "attribution": result.get("attribution"),
    }


def format_batch_for_meshy(family: Dict[str, Any]) -> List[Dict[str, Any]]:
    return [format_for_meshy(v["result"]) for v in family.get("variants", [])]
