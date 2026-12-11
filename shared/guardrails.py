"""Brand voice & factual compliance guardrails for The Elite Estate by One Prastha."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

KNOWLEDGE_PATH = Path(__file__).resolve().parent / "brand_knowledge.json"


def load_brand_knowledge() -> dict[str, Any]:
    """Load the single-source-of-truth brand knowledge JSON."""
    with KNOWLEDGE_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


ALLOWED_RERA_IDS = {
    "HRERA-PKL-SNP-785-2025",
    "HRERA-PKL-SNP-899-2026",
}

HYPE_PATTERNS = [
    r"\bguaranteed\s+returns?\b",
    r"\bdouble\s+your\s+money\b",
    r"\b100%\s+roi\b",
    r"\blimited\s+time\s+only\s+hurry\b",
    r"\bget\s+rich\b",
    r"\bsecret\s+discount\b",
]

# Only EOI amounts (Rs 2 lakh, Rs 10 lakh) are verified in the brief.
INVENTED_PRICE_PATTERN = re.compile(
    r"(?:₹|rs\.?|inr)\s*[\d,.]+\s*(?:(?:lakh|lac)s?\s*(?:per\s*|/\s*)?(?:sq\.?\s*yd|sqyd|gaj)|cr|crore|(?:per\s*|/\s*)(?:sq\.?\s*yd|sqyd|gaj)|k\s*(?:per\s*|/\s*)(?:sq\.?\s*yd|sqyd|gaj))",
    re.IGNORECASE,
)


def audit_copy(text: str, require_rera_if_mentioned: bool = True) -> dict[str, Any]:
    """Audit generated copy against brief rules & brand voice.

    Returns a structured report with violations, warnings, and auto-remediated text.
    """
    violations: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    fixed_text = text

    # Rule 1: Must say "gardens", never "greens" (as a noun/brand phrase)
    greens_matches = re.findall(r"\bgreens\b", fixed_text, flags=re.IGNORECASE)
    if greens_matches:
        violations.append(
            {
                "rule": "brand_terminology",
                "detail": f"Found prohibited word 'greens' ({len(greens_matches)}x). Brand rule requires 'gardens'.",
                "action": "Auto-replaced with 'gardens'.",
            }
        )
        fixed_text = re.sub(
            r"\bGreens\b", "Gardens", re.sub(r"\bgreens\b", "gardens", fixed_text)
        )

    # Rule 2: No hype or false promises
    for pattern in HYPE_PATTERNS:
        match = re.search(pattern, fixed_text, flags=re.IGNORECASE)
        if match:
            violations.append(
                {
                    "rule": "no_hype_promises",
                    "detail": f"Detected hype/promise phrase: '{match.group(0)}'.",
                    "action": "Requires human edit before approval.",
                }
            )

    # Rule 3: No invented plot prices / per-sq-yd rates
    price_match = INVENTED_PRICE_PATTERN.search(fixed_text)
    if price_match:
        violations.append(
            {
                "rule": "no_invented_pricing",
                "detail": f"Unverified price figure detected: '{price_match.group(0)}'. Only EOI amounts (Rs 2 lakh / Rs 10 lakh) are verified.",
                "action": "Blocked from auto-queue; human verification required.",
            }
        )

    # Rule 4: If RERA is discussed, verify exact HRERA IDs are cited
    if require_rera_if_mentioned and re.search(r"\brera\b", fixed_text, flags=re.IGNORECASE):
        cited = [rid for rid in ALLOWED_RERA_IDS if rid in fixed_text]
        if not cited:
            warnings.append(
                {
                    "rule": "rera_citation",
                    "detail": "RERA mentioned without citing exact HRERA registration numbers.",
                    "action": "Include HRERA-PKL-SNP-785-2025 / HRERA-PKL-SNP-899-2026.",
                }
            )

    # Rule 5: Check if any unfamiliar HRERA-like string was hallucinated
    found_rera = re.findall(r"HRERA-[A-Z0-9\-]+", fixed_text)
    for rid in found_rera:
        if rid not in ALLOWED_RERA_IDS:
            violations.append(
                {
                    "rule": "unverified_rera_id",
                    "detail": f"Hallucinated or unverified RERA ID: '{rid}'.",
                    "action": "Blocked immediately.",
                }
            )

    return {
        "passed": len(violations) == 0,
        "auto_fixed": fixed_text != text,
        "original_text": text,
        "sanitized_text": fixed_text,
        "violations": violations,
        "warnings": warnings,
    }
