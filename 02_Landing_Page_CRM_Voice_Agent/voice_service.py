"""Task 2: 2-Minute AI Voice Qualification Agent + Vapi/Retell Production Config."""

from __future__ import annotations

import json
from typing import Any

from shared.gemini_client import generate_with_gemini
from shared.guardrails import audit_copy, load_brand_knowledge


def build_voice_system_prompt(lead_name: str, existing_context: dict[str, str]) -> str:
    kb = load_brand_knowledge()
    return (
        "You are 'Aarav', a warm, polished, trustworthy AI Property Advisor calling on behalf of "
        "The Elite Estate by One Prastha (Sector 91, Sonipat).\n"
        f"You are speaking with {lead_name} in a short ~2-minute qualification demo call.\n"
        "YOUR GOAL: Naturally qualify 4 fields in a friendly Hinglish/English conversational tone "
        "(1 short question at a time, max 2-3 sentences per turn):\n"
        "1. plot_size (90 to 179 sq yd at The Elite Address, or larger plot at The Elite Residences)\n"
        "2. budget (EOI readiness: Rs 2 lakh queue vs Rs 10 lakh assured allotment, closing 27 Dec 2026, or general budget)\n"
        "3. purpose (Self-use home for family vs Land appreciation investment)\n"
        "4. site_visit_time (Preferred day & time to visit Sector 91, Sonipat)\n\n"
        "STRICT BRAND RULES:\n"
        "- Always say 'gardens', NEVER say 'greens'.\n"
        "- NEVER invent per-sq-yd prices or guarantee ROI.\n"
        "- If asked about RERA, cite HRERA-PKL-SNP-785-2025 (Residences) and HRERA-PKL-SNP-899-2026 (Address).\n"
        f"EXISTING LEAD CONTEXT: {json.dumps(existing_context, ensure_ascii=False)}\n"
        f"VERIFIED FACTS: {json.dumps(kb, ensure_ascii=False)}"
    )


def _fallback_voice_turn(
    user_utterance: str,
    state: dict[str, Any],
    lead_name: str,
) -> dict[str, Any]:
    """Deterministic conversational fallback if Gemini API errors out during live demo."""
    text = user_utterance.lower()
    extracted = dict(state)

    if any(k in text for k in ["90", "100", "110", "120", "125", "140", "150", "160", "179", "sq", "gaj", "yard"]):
        extracted["plot_size"] = user_utterance.strip()
    if any(k in text for k in ["10", "2", "lakh", "lac", "cr", "crore", "eoi", "budget", "assured", "queue"]):
        if any(k in text for k in ["10", "assured", "cr", "crore"]):
            extracted["budget"] = "EOI Rs 10 Lakh (Assured Allotment)"
        elif "2" in text or "queue" in text:
            extracted["budget"] = "EOI Rs 2 Lakh (Priority Queue)"
        else:
            extracted["budget"] = user_utterance.strip()
    if any(k in text for k in ["self", "family", "home", "ghar", "khud", "live", "stay"]):
        extracted["purpose"] = "Self-use family home"
    elif any(k in text for k in ["invest", "appreciation", "resale", "return"]):
        extracted["purpose"] = "Investment (land appreciation)"
    if any(k in text for k in ["sat", "sun", "mon", "tue", "wed", "thu", "fri", "weekend", "am", "pm", "morning", "evening", "baje", "tomorrow", "kal"]):
        extracted["site_visit_time"] = user_utterance.strip()

    if not extracted.get("plot_size"):
        reply = f"Great to connect, {lead_name}! To help share the right layout, what plot size are you considering — around 90 to 179 sq yd in The Elite Address, or a larger plot?"
    elif not extracted.get("purpose"):
        reply = "Got it, thank you! Are you looking at this plot to build a home for your family, or primarily as a long-term land investment?"
    elif not extracted.get("budget"):
        reply = "Wonderful. Right now our EOI window closes on 27 December 2026 — Rs 2 lakh reserves a queue spot and Rs 10 lakh gives assured allotment. Which EOI option or budget comfort fits you best?"
    elif not extracted.get("site_visit_time"):
        reply = "Perfect, we've noted that. Would you like to visit Sector 91, Sonipat this Saturday or Sunday to walk through our 14 themed gardens in person? What time works best?"
    else:
        reply = (
            f"Thank you so much, {lead_name}! I've captured your preferences — {extracted['plot_size']} for {extracted['purpose']}, "
            f"{extracted['budget']}, and your visit preference for {extracted['site_visit_time']}. "
            "Our senior advisor will send your official HRERA confirmation shortly. Have a wonderful day!"
        )

    completed = all(bool(extracted.get(k)) for k in ("plot_size", "budget", "purpose", "site_visit_time"))
    return {
        "agent_reply": reply,
        "extracted": extracted,
        "call_complete": completed,
    }


def process_voice_turn(
    lead_name: str,
    user_utterance: str,
    transcript: list[dict[str, str]],
    current_extracted: dict[str, Any],
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Run one conversational voice turn through Gemini 3.5 Flash + Brand Guardrails."""
    fallback = _fallback_voice_turn(user_utterance, current_extracted, lead_name)
    history_str = "\n".join(f"{t['role'].upper()}: {t['text']}" for t in transcript[-8:])
    prompt = (
        f"Conversation so far:\n{history_str}\n\n"
        f"Caller just said: \"{user_utterance}\"\n"
        f"Currently captured fields: {json.dumps(current_extracted, ensure_ascii=False)}\n\n"
        "Update any newly revealed fields (keep existing non-empty values unless caller changed them) "
        "and generate Aarav's next natural spoken response (max 2-3 short conversational sentences, easy to read aloud by TTS). "
        "If all 4 fields (plot_size, budget, purpose, site_visit_time) are now captured, warmly wrap up the call and set call_complete=true.\n"
        "Return strict JSON with keys: agent_reply (string), call_complete (boolean), "
        "extracted (object with plot_size, budget, purpose, site_visit_time)."
    )
    res = generate_with_gemini(
        system_instruction=build_voice_system_prompt(lead_name, current_extracted),
        user_prompt=prompt,
        fallback_payload=fallback,
        api_key_override=api_key_override,
        fast_mode=True,
    )
    data = res["data"]
    raw_reply = data.get("agent_reply", fallback["agent_reply"])
    guardrail = audit_copy(raw_reply, require_rera_if_mentioned=False)
    ext = data.get("extracted", fallback["extracted"])
    merged = {
        "plot_size": (ext.get("plot_size") or current_extracted.get("plot_size") or "").strip(),
        "budget": (ext.get("budget") or current_extracted.get("budget") or "").strip(),
        "purpose": (ext.get("purpose") or current_extracted.get("purpose") or "").strip(),
        "site_visit_time": (ext.get("site_visit_time") or current_extracted.get("site_visit_time") or "").strip(),
    }
    complete = bool(data.get("call_complete")) or all(bool(v) for v in merged.values())
    return {
        "agent_reply": guardrail["sanitized_text"],
        "extracted": merged,
        "call_complete": complete,
        "guardrail_passed": guardrail["passed"],
        "provider": res["provider"],
        "model": res["model"],
        "latency_ms": res["latency_ms"],
    }


def get_vapi_export_config(webhook_base: str = "http://127.0.0.1:8080") -> dict[str, Any]:
    """Return production-ready Vapi / Retell Assistant JSON configuration."""
    return {
        "name": "OnePrastha-EliteEstate-Qualifier",
        "transcriber": {"provider": "deepgram", "model": "nova-2", "language": "en-IN"},
        "model": {
            "provider": "google",
            "model": "gemini-3.5-flash",
            "systemPrompt": build_voice_system_prompt("{{customer_name}}", {"project": "The Elite Estate"}),
        },
        "voice": {"provider": "11labs", "voiceId": "indian-warm-advisor"},
        "firstMessage": (
            "Namaste {{customer_name}}, this is Aarav calling from The Elite Estate by One Prastha in Sector 91, Sonipat. "
            "Thank you for your inquiry! Do you have two quick minutes so I can match the right plot size and garden walkthrough slot for you?"
        ),
        "maxDurationSeconds": 150,
        "serverUrl": f"{webhook_base}/api/task2/vapi-webhook",
        "analysisPlan": {
            "structuredDataSchema": {
                "type": "object",
                "properties": {
                    "plot_size": {"type": "string"},
                    "budget": {"type": "string"},
                    "purpose": {"type": "string", "enum": ["Self-use family home", "Investment (land appreciation)"]},
                    "site_visit_time": {"type": "string"},
                },
                "required": ["plot_size", "budget", "purpose", "site_visit_time"],
            }
        },
    }

