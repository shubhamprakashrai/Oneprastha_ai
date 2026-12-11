"""Gemini API client with verified deterministic fallback for offline/keyless demos."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from shared.guardrails import audit_copy, load_brand_knowledge

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def get_gemini_status() -> dict[str, Any]:
    """Return whether a Gemini API key is configured (without exposing the secret)."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip() or "gemini-3.5-flash"
    return {
        "configured": bool(key),
        "model": model,
        "mode": "live_gemini" if key else "verified_local_fallback",
    }


def generate_with_gemini(
    system_instruction: str,
    user_prompt: str,
    fallback_payload: dict[str, Any],
    api_key_override: str | None = None,
    fast_mode: bool = False,
) -> dict[str, Any]:
    """Call Gemini API expecting JSON output, falling back gracefully on missing key, timeout, or error."""
    key = (api_key_override or os.getenv("GEMINI_API_KEY", "")).strip()
    env_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash").strip() or "gemini-3.5-flash"
    model = "gemini-3.5-flash-lite" if fast_mode else env_model
    started = time.perf_counter()

    if not key:
        return {
            "provider": "verified_local_fallback",
            "model": "deterministic-brand-engine",
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "prompt_used": user_prompt,
            "data": fallback_payload,
            "error": None,
        }

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(timeout=12_000),
        )
        response = client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                temperature=0.4,
            ),
        )
        raw_text = (response.text or "").strip()
        parsed = json.loads(raw_text)
        return {
            "provider": "gemini_api",
            "model": model,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "prompt_used": user_prompt,
            "data": parsed,
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "provider": "verified_local_fallback_on_error",
            "model": model,
            "latency_ms": round((time.perf_counter() - started) * 1000, 1),
            "prompt_used": user_prompt,
            "data": fallback_payload,
            "error": str(exc),
        }


def build_social_system_prompt() -> str:
    """Construct the strict brand-grounded system prompt for Task 1."""
    kb = load_brand_knowledge()
    return (
        "You are the AI Social Media Lead for The Elite Estate by One Prastha "
        "(Sector 91, Sonipat, Haryana).\n"
        "STRICT RULES:\n"
        "1. Voice: Luxury, warm, trustworthy. Never use hype or false promises.\n"
        "2. Mandatory terminology: Always say 'gardens', NEVER say 'greens'.\n"
        "3. Facts only: Use ONLY the verified JSON facts below. Never invent plot prices, "
        "per-sq-yd rates, discounts, or approvals.\n"
        f"VERIFIED_FACTS:\n{json.dumps(kb, ensure_ascii=False)}"
    )


def audit_generated_bundle(text_fields: list[str]) -> dict[str, Any]:
    """Run brand-voice and factual guardrails across multiple output strings."""
    combined = "\n".join(text_fields)
    return audit_copy(combined)

