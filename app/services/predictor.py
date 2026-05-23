"""
Predictor Service
─────────────────
Extracts features from an uploaded meme (image + caption + metadata)
and returns platform-specific popularity predictions.
"""
from __future__ import annotations

import os
import re
import math
import colorsys
import logging
from datetime import datetime
from typing import Any

import joblib
import numpy as np
from PIL import Image, ImageStat

logger = logging.getLogger(__name__)

# ── Lazy model cache ───────────────────────────────────────────────────────────
_MODEL_CACHE: dict[str, Any] = {}

PLATFORMS = ["instagram", "reddit", "facebook", "x"]

VIRALITY_LABELS = [
    (80, "Viral"),
    (65, "High"),
    (45, "Medium"),
    (0,  "Low"),
]

PLATFORM_ICONS = {
    "instagram": "📸",
    "reddit":    "🤖",
    "facebook":  "👥",
    "x":         "𝕏",
}

PLATFORM_TIPS: dict[str, dict[str, str]] = {
    "instagram": {
        "High":   "Great pick — bright, colourful images dominate Reels & Explore.",
        "Medium": "Boost: add vivid colours, a face, and post 9-11 AM or 6-9 PM.",
        "Low":    "Try a warmer colour palette and a relatable, emoji-rich caption.",
    },
    "reddit":    {
        "High":   "Reddit will love this — wit and relatability score big.",
        "Medium": "Add a longer, clever caption and remove excessive emojis.",
        "Low":    "Rewrite caption to be more ironic or self-referential.",
    },
    "facebook":  {
        "High":   "Perfect for shares — positive sentiment and faces win here.",
        "Medium": "Add a question at the end to boost comments and reach.",
        "Low":    "Facebook prefers warm, positive content with recognisable faces.",
    },
    "x":         {
        "High":   "Built to go viral — short, punchy, trending format.",
        "Medium": "Trim the caption & add 2-3 trending hashtags.",
        "Low":    "X loves hot takes. Keep it under 100 characters and add a hook.",
    },
}


def _load_model(model_path: str) -> dict[str, Any] | None:
    if model_path in _MODEL_CACHE:
        return _MODEL_CACHE[model_path]
    if not os.path.exists(model_path):
        logger.warning("Model not found at %s — using heuristic predictor.", model_path)
        return None
    artifact = joblib.load(model_path)
    _MODEL_CACHE[model_path] = artifact
    return artifact


# ─────────────────────────────────────────────────────────────
# Image feature extraction
# ─────────────────────────────────────────────────────────────

def _analyse_image(image_path: str) -> dict[str, float]:
    """Return brightness, colorfulness, has_faces, aspect_ratio."""
    defaults = {"brightness": 0.5, "colorfulness": 0.5, "has_faces": 0.0, "aspect_ratio": 1.0}
    try:
        img = Image.open(image_path).convert("RGB")
        w, h = img.size
        aspect_ratio = round(w / h, 2) if h else 1.0

        # Brightness (0–1)
        stat = ImageStat.Stat(img)
        brightness = sum(stat.mean[:3]) / (3 * 255)

        # Colorfulness using Hasler & Süsstrunk metric
        r, g, b = img.split()
        rg = np.array(r, dtype=float) - np.array(g, dtype=float)
        yb = 0.5 * (np.array(r, dtype=float) + np.array(g, dtype=float)) - np.array(b, dtype=float)
        std_rg, std_yb = rg.std(), yb.std()
        mu_rg, mu_yb = rg.mean(), yb.mean()
        colorfulness = math.sqrt(std_rg**2 + std_yb**2) + 0.3 * math.sqrt(mu_rg**2 + mu_yb**2)
        colorfulness = min(colorfulness / 150, 1.0)  # normalise

        # Face proxy: detect skin-coloured regions (fast heuristic, no heavy deps)
        small = img.resize((64, 64))
        skin_pixels = 0
        total = 64 * 64
        for px in small.getdata():
            r_v, g_v, b_v = px
            if r_v > 95 and g_v > 40 and b_v > 20 and r_v > g_v and r_v > b_v and (r_v - min(g_v, b_v)) > 15:
                skin_pixels += 1
        has_faces = 1.0 if (skin_pixels / total) > 0.08 else 0.0

        return {
            "brightness":   round(brightness, 4),
            "colorfulness": round(colorfulness, 4),
            "has_faces":    has_faces,
            "aspect_ratio": aspect_ratio,
        }
    except Exception as exc:
        logger.error("Image analysis failed: %s", exc)
        return defaults


# ─────────────────────────────────────────────────────────────
# Caption feature extraction
# ─────────────────────────────────────────────────────────────

def _analyse_caption(caption: str) -> dict[str, float]:
    caption = caption or ""
    word_count = len(caption.split())
    emoji_count = sum(1 for ch in caption if ord(ch) > 0x1F300)
    hashtag_count = caption.count("#")
    question_mark = float(caption.strip().endswith("?"))
    exclamation_mark = float("!" in caption)

    # Simple sentiment via keyword lists (no NLTK dependency at runtime)
    pos_words = {"love", "great", "amazing", "wow", "best", "happy", "win", "funny",
                 "lol", "haha", "awesome", "perfect", "cute", "good", "nice"}
    neg_words = {"hate", "bad", "worst", "sad", "fail", "terrible", "awful", "stupid",
                 "dumb", "ugly", "boring", "annoying", "horrible", "wrong"}
    tokens = set(re.sub(r"[^a-zA-Z\s]", "", caption.lower()).split())
    pos_hits = len(tokens & pos_words)
    neg_hits = len(tokens & neg_words)
    total_hits = pos_hits + neg_hits
    sentiment_score = (pos_hits - neg_hits) / max(total_hits, 1)
    if total_hits == 0:
        sentiment_score = 0.0

    # Subjectivity proxy
    opinion_words = {"think", "feel", "believe", "seems", "looks", "probably",
                     "maybe", "perhaps", "should", "could", "would"}
    subjectivity = min(len(tokens & opinion_words) / max(word_count, 1) * 10, 1.0)

    # Relatability proxy (first-person, common phrases)
    first_person = sum(1 for w in caption.lower().split() if w in {"i", "me", "my", "we", "our"})
    relatability_score = min(first_person / max(word_count, 1) * 5 + 0.2, 1.0)

    return {
        "caption_length":   len(caption),
        "word_count":       word_count,
        "emoji_count":      emoji_count,
        "hashtag_count":    hashtag_count,
        "sentiment_score":  round(sentiment_score, 4),
        "subjectivity":     round(subjectivity, 4),
        "question_mark":    question_mark,
        "exclamation_mark": exclamation_mark,
        "relatability_score": round(relatability_score, 4),
    }


# ─────────────────────────────────────────────────────────────
# Heuristic fallback predictor
# ─────────────────────────────────────────────────────────────

def _heuristic_predict(features: dict[str, float]) -> dict[str, float]:
    """Platform-specific scores based on weighted feature sums (no ML model)."""
    s = features
    base = (
        12 * s["relatability_score"]
        + 8  * (s["sentiment_score"] + 1) / 2
        + 6  * s["colorfulness"]
        + 4  * min(s["emoji_count"] / 5, 1)
        + 3  * s["has_faces"]
        + 3  * s["brightness"]
    )

    scores = {
        "instagram": base + 15*s["brightness"] + 12*s["colorfulness"] + 8*s["has_faces"]
                           - 0.04*s["caption_length"] + 4*min(s["emoji_count"]/3,1),
        "reddit":    base + 12*s["subjectivity"] + 10*s["relatability_score"]
                           + 0.03*s["caption_length"] - 4*s["has_faces"] - 2*min(s["emoji_count"]/3,1),
        "facebook":  base + 12*(s["sentiment_score"]+1)/2 + 10*s["has_faces"]
                           + 4*s["question_mark"] + 0.02*s["caption_length"],
        "x":         base + 12*s["is_trending_format"] + 8*min(s["hashtag_count"]/5,1)
                           + 6*s["exclamation_mark"] - 0.05*s["caption_length"],
    }
    # Normalise each score to [20, 95]
    return {p: round(min(max(v * 1.5 + 20, 5), 95), 1) for p, v in scores.items()}


# ─────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────

def predict_meme(
    image_path: str,
    caption: str = "",
    category: str = "",
    tags: str = "",
    target_audience: str = "",
    model_path: str = "",
) -> dict[str, Any]:
    """
    Returns:
        {
          "platform_scores": {"instagram": 72.3, "reddit": 55.1, ...},
          "overall_score":   65.4,
          "virality_label":  "High",
          "image_features":  {...},
          "caption_features": {...},
          "tips": {"instagram": "...", ...},
        }
    """
    img_feats = _analyse_image(image_path)
    cap_feats = _analyse_caption(caption)

    now = datetime.utcnow()
    hour_posted = now.hour
    is_weekend = float(now.weekday() >= 5)

    meme_categories = ["reaction", "text", "object", "animal", "celebrity", "gaming", "political", "other"]
    meme_cat_idx = meme_categories.index(category.lower()) if category.lower() in meme_categories else 7
    is_trending = 1.0 if any(t.strip().lower() in {"trending", "viral", "meme", "fyp"} for t in tags.split(",")) else 0.0

    features: dict[str, float] = {
        **cap_feats,
        "image_brightness":   img_feats["brightness"],
        "image_colorfulness": img_feats["colorfulness"],
        "has_faces":          img_feats["has_faces"],
        "aspect_ratio":       img_feats["aspect_ratio"],
        "hour_posted":        float(hour_posted),
        "is_weekend":         is_weekend,
        "meme_category":      float(meme_cat_idx),
        "is_trending_format": is_trending,
        # shorthand keys for heuristic
        "brightness":         img_feats["brightness"],
        "colorfulness":       img_feats["colorfulness"],
    }

    # Try ML model first
    platform_scores: dict[str, float] = {}
    artifact = _load_model(model_path) if model_path else None
    if artifact:
        try:
            feat_order = artifact["feature_cols"]
            X = np.array([[features.get(c, 0.0) for c in feat_order]])
            raw = artifact["pipeline"].predict(X)[0]
            platform_scores = {p: round(float(np.clip(v, 0, 100)), 1) for p, v in zip(PLATFORMS, raw)}
        except Exception as exc:
            logger.error("ML prediction failed (%s); falling back to heuristic.", exc)

    if not platform_scores:
        platform_scores = _heuristic_predict(features)

    overall = round(sum(platform_scores.values()) / len(platform_scores), 1)

    label = "Low"
    for threshold, lbl in VIRALITY_LABELS:
        if overall >= threshold:
            label = lbl
            break

    def _tip(platform: str, score: float) -> str:
        bucket = "High" if score >= 65 else ("Medium" if score >= 45 else "Low")
        return PLATFORM_TIPS.get(platform, {}).get(bucket, "")

    tips = {p: _tip(p, s) for p, s in platform_scores.items()}

    return {
        "platform_scores":  platform_scores,
        "overall_score":    overall,
        "virality_label":   label,
        "image_features":   img_feats,
        "caption_features": cap_feats,
        "tips":             tips,
    }


def virality_label_for_score(score: float) -> str:
    for threshold, label in VIRALITY_LABELS:
        if score >= threshold:
            return label
    return "Low"
