"""
Caption Suggester
─────────────────
Uses the Anthropic API to generate platform-optimised caption suggestions.
Falls back to rule-based suggestions if the API key is not configured.
"""
from __future__ import annotations

import json
import os
import logging

logger = logging.getLogger(__name__)

FALLBACK_TEMPLATES = {
    "instagram": [
        "When life gives you lemons, make content 🍋✨ #meme #relatable #funny",
        "Me vs. Monday morning 😅 Drop a 💯 if you felt this! #mood #vibes",
        "POV: you finally understand the assignment 🔥 #winning #fyp",
    ],
    "reddit": [
        "Tell me you've been there without telling me you've been there.",
        "Science has gone too far. Or has it gone far enough?",
        "Found this in the wild. This is fine. Everything is fine.",
    ],
    "facebook": [
        "Tag a friend who needs to see this! 😂 Like and share if you agree!",
        "This is literally me every single day. Who else? 👇",
        "Sometimes you just need to laugh. Share the joy! ❤️😂",
    ],
    "x": [
        "this is unironically the funniest thing I've seen all week",
        "the accuracy of this meme is actually haunting me 💀",
        "thread: things that live in my head rent free (1/1) 🧵",
    ],
}


def _call_anthropic(
    api_key: str,
    caption: str,
    category: str,
    platform_scores: dict[str, float],
    virality_label: str,
) -> list[dict]:
    """Call Claude API and return structured suggestions."""
    try:
        import anthropic  # type: ignore

        client = anthropic.Anthropic(api_key=api_key)

        platforms_ranked = sorted(platform_scores.items(), key=lambda x: x[1], reverse=True)
        top_platforms = [p for p, _ in platforms_ranked[:2]]

        system_prompt = """You are a viral meme caption expert. 
        Return ONLY a JSON array (no markdown, no explanation) with exactly 4 caption suggestions.
        Each element must be an object: {"platform": "...", "caption": "...", "reason": "..."}
        Platforms: instagram, reddit, facebook, x"""

        user_prompt = f"""Original caption: "{caption or 'No caption provided'}"
Meme category: {category or 'general'}
Current virality: {virality_label}
Best platforms: {', '.join(top_platforms)}

Generate 4 improved captions (one per platform: instagram, reddit, facebook, x) 
that will maximise virality for each platform's culture and algorithm."""

        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=800,
            messages=[{"role": "user", "content": user_prompt}],
            system=system_prompt,
        )

        raw = message.content[0].text.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(raw)

    except Exception as exc:
        logger.error("Anthropic caption generation failed: %s", exc)
        return []


def _fallback_suggestions(
    caption: str,
    platform_scores: dict[str, float],
) -> list[dict]:
    """Rule-based fallback suggestions."""
    suggestions = []
    for platform in ["instagram", "reddit", "facebook", "x"]:
        templates = FALLBACK_TEMPLATES[platform]
        best = templates[0] if not caption else templates[min(len(caption) % 3, len(templates) - 1)]
        suggestions.append({
            "platform": platform,
            "caption":  best,
            "reason":   f"Optimised for {platform}'s content culture and peak engagement.",
        })
    return suggestions


def generate_caption_suggestions(
    caption: str = "",
    category: str = "",
    platform_scores: dict | None = None,
    virality_label: str = "Medium",
    api_key: str = "",
) -> list[dict]:
    """
    Returns a list of dicts:
        [{"platform": "instagram", "caption": "...", "reason": "..."}, ...]
    """
    platform_scores = platform_scores or {}

    if api_key:
        suggestions = _call_anthropic(api_key, caption, category, platform_scores, virality_label)
        if suggestions:
            return suggestions

    return _fallback_suggestions(caption, platform_scores)
