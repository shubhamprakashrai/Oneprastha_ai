"""Task 1: Social Media AI Agent working slice + Multi-DM Overnight Inbox + Human-in-the-Loop Gate."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from shared.gemini_client import (
    build_social_system_prompt,
    generate_with_gemini,
)
from shared.guardrails import audit_copy
from shared.image_engine import (
    LAYOUT_STYLES,
    pick_distinct_batch,
    resolve_slide_background,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
QUEUE_FILE = ROOT_DIR / "data" / "task1_queue.json"

DEFAULT_IG_POST = {
    "id": "ig_post_01",
    "channel": "Instagram Carousel (4:5 · 5 Slides)",
    "title": "World of Gardens — The Elite Address & Estate Overview",
    "layout_style": "editorial_bottom",
    "slides": [
        {
            "slide_no": 1,
            "eyebrow": "SECTOR 91, SONIPAT · 64 ACRES",
            "headline": "A World of Gardens, Built for Generations",
            "subtext": "Introducing The Elite Estate by One Prastha — where calm, garden-led living meets NCR connectivity.",
            "image": "official/elite-gate.webp",
            "image_source": "official (elite-gate.webp)",
        },
        {
            "slide_no": 2,
            "eyebrow": "14 THEMED GARDENS",
            "headline": "Mornings Surrounded by Harmony Garden",
            "subtext": "Designed around 14 themed gardens, organic farming pockets, and shaded walkways — space to breathe, not just concrete.",
            "image": "official/centre-court.webp",
            "image_source": "official (centre-court.webp)",
        },
        {
            "slide_no": 3,
            "eyebrow": "THE ELITE ADDRESS · 5.7 ACRES",
            "headline": "96 Exclusive Plots · 90 to 179 Sq Yd",
            "subtext": "Your own freehold plot paired with a dedicated 10,000 sq ft clubhouse — gym, co-working, cafe & pool.",
            "image": "official/villa-2.webp",
            "image_source": "official (villa-2.webp)",
        },
        {
            "slide_no": 4,
            "eyebrow": "TOWNSHIP TRUST & CARE",
            "headline": "45,000 Sq Ft Clubhouses & Everyday Ease",
            "subtext": "Gated township with 24/7 CCTV, milk booths, and verified HRERA registrations for complete family peace of mind.",
            "image": "official/club-evening.webp",
            "image_source": "official (club-evening.webp)",
        },
        {
            "slide_no": 5,
            "eyebrow": "EXPRESSION OF INTEREST OPEN",
            "headline": "Reserve Your Place Before 27 Dec 2026",
            "subtext": "EOI: Rs 2 lakh for queue priority · Rs 10 lakh for assured allotment. HRERA-PKL-SNP-785-2025 & HRERA-PKL-SNP-899-2026.",
            "image": "official/aerial.webp",
            "image_source": "official (aerial.webp)",
        },
    ],
    "caption": (
        "Most plotted developments promise open space and deliver narrow lanes. "
        "At The Elite Estate by One Prastha in Sector 91, Sonipat, 64 acres are thoughtfully planned around 14 themed gardens — "
        "including the signature Harmony Garden.\n\n"
        "Within this masterplan, The Elite Address brings just 96 plots (90 to 179 sq yd) with its own 10,000 sq ft clubhouse "
        "(gym, co-working, cafe, and pool), alongside 45,000 sq ft of township clubhouses, 24/7 CCTV gated security, milk booths, and organic farming.\n\n"
        "Expression of Interest is now open until 27 December 2026:\n"
        "• Rs 2 lakh for a place in the queue\n"
        "• Rs 10 lakh for assured allotment\n\n"
        "RERA Registered: Elite Residences (HRERA-PKL-SNP-785-2025) | Elite Address (HRERA-PKL-SNP-899-2026).\n"
        "DM us 'GARDENS' or visit oneprastha.com to book a quiet family walkthrough."
    ),
    "hashtags": [
        "#OnePrastha",
        "#TheEliteEstate",
        "#TheEliteAddress",
        "#WorldOfGardens",
        "#Sector91Sonipat",
        "#DelhiNCRPlots",
        "#PlottedTownship",
        "#HRERAApproved",
        "#BuildYourOwnHome",
    ],
    "prompt_used": (
        "Create a 5-slide luxury Instagram carousel for Delhi NCR families (age 32-50) introducing "
        "The Elite Estate by One Prastha (64 acres, 14 themed gardens, The Elite Address 96 plots 90-179 sq yd, "
        "EOI Rs 2L/10L closing 27 Dec 2026, both HRERA numbers). Use 'gardens', never 'greens'. No invented prices."
    ),
}

SEED_DM_INBOX = [
    {
        "id": "dm_01",
        "platform": "Instagram",
        "sender_handle": "@rohit_ncr_buyer",
        "received_at": "02:14 AM IST",
        "source_post": "IG Published Carousel · 'RERA & Allotment Guide'",
        "intent_tag": "RERA & Price Skeptic",
        "risk_level": "high_risk_human_gate",
        "incoming_message": "Price kya hai? Is it really RERA approved or just paperwork? I don't want to get stuck like my last investment.",
        "reply_text": (
            "Hi Rohit, completely understand your concern — after a tough past experience, verifying paperwork first is the smartest thing you can do.\n\n"
            "Yes, both phases of The Elite Estate in Sector 91, Sonipat are officially Haryana RERA registered, and you can cross-check them directly on the HRERA portal:\n"
            "• The Elite Residences (58 acres): HRERA-PKL-SNP-785-2025\n"
            "• The Elite Address (5.7 acres, 96 plots): HRERA-PKL-SNP-899-2026\n\n"
            "On pricing: we don't share rough quotes over DM because total value depends on plot size (90 to 179 sq yd in The Elite Address) and garden-facing location. "
            "Right now, our Expression of Interest (EOI) window is open till 27 December 2026 — Rs 2 lakh reserves a place in the queue, and Rs 10 lakh secures assured allotment.\n\n"
            "If you'd like, our team can share the official RERA certificate link via info@oneprastha.com (+91-8100884008) or arrange a calm site walkthrough in Sector 91. Which works better for you?"
        ),
    },
    {
        "id": "dm_02",
        "platform": "Instagram",
        "sender_handle": "@ankita.kapoor.del",
        "received_at": "11:42 PM IST",
        "source_post": "IG Reel Comment-to-DM Trigger: 'GARDENS'",
        "intent_tag": "Brochure & Family Visit",
        "risk_level": "safe_bulk_eligible",
        "incoming_message": "GARDENS — would love to see the 14 themed gardens masterplan and visit this Sunday with my parents.",
        "reply_text": (
            "Hi Ankita! Thank you for reaching out about The Elite Estate in Sector 91, Sonipat.\n\n"
            "Our 64-acre township is designed around 14 themed gardens (including Harmony Garden), organic farming pockets, and about 45,000 sq ft of clubhouses with 24/7 CCTV gated security — ideal for multi-generational family living.\n\n"
            "We would be delighted to host you and your parents this Sunday for a quiet site walkthrough. Please share a preferred morning or afternoon slot (or call +91-8100884008) and our advisor will share the official brochure and location pin."
        ),
    },
    {
        "id": "dm_03",
        "platform": "Instagram",
        "sender_handle": "@vikram_rohini_38",
        "received_at": "12:08 AM IST",
        "source_post": "IG Post · 'The Elite Address 96 Plots'",
        "intent_tag": "Plot Size & Clubhouse",
        "risk_level": "safe_bulk_eligible",
        "incoming_message": "In The Elite Address, what plot sizes are available and does it have its own clubhouse or shared with the whole 64 acres?",
        "reply_text": (
            "Hi Vikram! Great question.\n\n"
            "The Elite Address is a focused 5.7-acre enclave with just 96 plots ranging from 90 to 179 sq yd. "
            "It has its own dedicated 10,000 sq ft clubhouse featuring a gym, co-working space, cafe, and pool — right beside Harmony Garden — in addition to the township's 45,000 sq ft of clubhouses and 14 themed gardens.\n\n"
            "Would you like our team at info@oneprastha.com (+91-8100884008) to share the layout options for sizes between 90 and 179 sq yd?"
        ),
    },
    {
        "id": "dm_04",
        "platform": "LinkedIn",
        "sender_handle": "Sanjay Malhotra (LinkedIn DM)",
        "received_at": "01:19 AM IST",
        "source_post": "LinkedIn Post · 'EOI Window Till 27 Dec'",
        "intent_tag": "EOI ₹2L vs ₹10L Rules",
        "risk_level": "high_risk_human_gate",
        "incoming_message": "Difference between 2 lakh and 10 lakh EOI? Will 10 lakh guarantee my preferred corner plot and what's the deadline?",
        "reply_text": (
            "Hi Sanjay, happy to clarify the Expression of Interest (EOI) structure transparently:\n\n"
            "• Rs 2 lakh reserves a priority place in the allotment queue.\n"
            "• Rs 10 lakh provides assured allotment.\n"
            "• The current EOI window closes on 27 December 2026.\n\n"
            "Specific plot/corner selection happens as per official allotment terms during the allotment process rather than on DM promises. "
            "I can have a senior advisor from +91-8100884008 share the formal EOI note and walk you through available options — shall we schedule a quick call tomorrow?"
        ),
    },
    {
        "id": "dm_05",
        "platform": "YouTube",
        "sender_handle": "@meera_sharma_home (YT Comment)",
        "received_at": "01:55 AM IST",
        "source_post": "YouTube Short · 'Build My Holiday Ghar'",
        "intent_tag": "Ready Home vs Plot Clarification",
        "risk_level": "safe_bulk_eligible",
        "incoming_message": "Are these built villas or plots where we construct our own home?",
        "reply_text": (
            "Hi Meera! These are residential plots where your family owns the land and builds a home at your own pace.\n\n"
            "At The Elite Estate (Sector 91, Sonipat), The Elite Address offers 96 plots from 90 to 179 sq yd within a gated, 24/7 CCTV-secured township featuring 14 themed gardens, milk booths, and organic farming.\n\n"
            "Let us know if you'd like the official project details sent from info@oneprastha.com or want to visit the site!"
        ),
    },
    {
        "id": "dm_06",
        "platform": "Instagram",
        "sender_handle": "@arjun_sonipat_hub",
        "received_at": "03:10 AM IST",
        "source_post": "IG Direct Profile DM",
        "intent_tag": "Security & Daily Living",
        "risk_level": "safe_bulk_eligible",
        "incoming_message": "Planning to shift with elderly parents from Pitampura. Is it gated properly and are daily essentials available inside?",
        "reply_text": (
            "Hi Arjun, thoughtful question when planning for parents.\n\n"
            "The Elite Estate in Sector 91, Sonipat is planned as a completely gated township with 24/7 CCTV surveillance, wide internal roads, milk booths inside the community, organic farming spaces, and 14 themed gardens for calm morning and evening walks.\n\n"
            "We'd love to arrange a relaxed daytime site visit for you and your family so you can experience the space firsthand — just share a convenient day or reach us at +91-8100884008."
        ),
    },
    {
        "id": "dm_07",
        "platform": "LinkedIn",
        "sender_handle": "Neha Verma · Dubai (LinkedIn DM)",
        "received_at": "04:05 AM IST",
        "source_post": "LinkedIn Article · 'Sector 91 Sonipat Masterplan'",
        "intent_tag": "NRI Verification & Appreciation",
        "risk_level": "high_risk_human_gate",
        "incoming_message": "I live in Dubai and want long-term land appreciation in NCR. What ROI can I expect in 3 years and can I verify RERA online?",
        "reply_text": (
            "Hi Neha! Thank you for writing in from Dubai.\n\n"
            "While we never make projected ROI guarantees on land appreciation, you can evaluate the fundamentals directly: The Elite Estate spans 64 acres in Sector 91, Sonipat, with official Haryana RERA registrations you can verify online right away:\n"
            "• The Elite Residences: HRERA-PKL-SNP-785-2025\n"
            "• The Elite Address: HRERA-PKL-SNP-899-2026\n\n"
            "Our current EOI window (Rs 2 lakh queue / Rs 10 lakh assured allotment) is open till 27 December 2026. If you'd like an official documentation pack emailed to you from info@oneprastha.com or a video walkthrough of the site, please share your email!"
        ),
    },
    {
        "id": "dm_08",
        "platform": "LinkedIn",
        "sender_handle": "Karan Khanna · Gurugram (LinkedIn Comment)",
        "received_at": "05:22 AM IST",
        "source_post": "LinkedIn Carousel · '10,000 Sq Ft Clubhouse'",
        "intent_tag": "Co-working & Amenities",
        "risk_level": "safe_bulk_eligible",
        "incoming_message": "Wait does the clubhouse actually have a co-working space and cafe? I WFH 3 days a week.",
        "reply_text": (
            "Hi Karan! Yes — The Elite Address (96 plots, 90–179 sq yd) includes its own 10,000 sq ft clubhouse equipped with a co-working lounge, cafe, gym, and pool, overlooking Harmony Garden, plus about 45,000 sq ft of clubhouses across the wider 64-acre township.\n\n"
            "Happy to share the official clubhouse overview or book a visit — reach us anytime at +91-8100884008 or drop your preferred time here!"
        ),
    },
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def _build_initial_queue() -> dict[str, Any]:
    ig_audit = audit_copy(
        DEFAULT_IG_POST["caption"]
        + "\n"
        + " ".join(s["headline"] + " " + s["subtext"] for s in DEFAULT_IG_POST["slides"])
    )

    inbox_items: list[dict[str, Any]] = []
    for raw in SEED_DM_INBOX:
        g = audit_copy(raw["reply_text"])
        inbox_items.append(
            {
                **raw,
                "status": "pending_approval",
                "guardrail": g,
                "provider": "verified_local_fallback",
                "model": "deterministic-brand-engine",
                "updated_at": _now_iso(),
            }
        )

    return {
        "sandbox_mode": True,
        "ig_post": {
            **DEFAULT_IG_POST,
            "status": "pending_approval",
            "guardrail": ig_audit,
            "provider": "verified_local_fallback",
            "updated_at": _now_iso(),
        },
        "dm_inbox": inbox_items,
        "dm_reply": inbox_items[0],
        "audit_log": [
            {
                "timestamp": _now_iso(),
                "item_id": "ig_post_01",
                "actor": "AI Social Agent",
                "action": "generated_draft",
                "note": "5-slide carousel + caption drafted & passed Brand Guardrails. Waiting for human approval.",
            },
            {
                "timestamp": _now_iso(),
                "item_id": "overnight_dm_batch",
                "actor": "AI Overnight DM Triage",
                "action": "triaged_8_dms",
                "note": "8 post/comment/story DMs categorized (3 High-Risk HRERA/EOI held for individual review, 5 Safe Bulk-Eligible).",
            },
        ],
    }


def load_queue() -> dict[str, Any]:
    """Load or initialize the Task 1 approval queue (upgrading legacy schema if needed)."""
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not QUEUE_FILE.exists():
        data = _build_initial_queue()
        save_queue(data)
        return data
    with QUEUE_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if "dm_inbox" not in data or "platform" not in data["dm_inbox"][0]:
        fresh = _build_initial_queue()
        fresh["ig_post"] = data.get("ig_post", fresh["ig_post"])
        save_queue(fresh)
        return fresh
    return data


def save_queue(data: dict[str, Any]) -> None:
    """Persist Task 1 approval queue safely."""
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with QUEUE_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def regenerate_ig_post(
    topic_angle: str = "",
    image_mode: str = "auto",
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Generate fresh IG copy + pick distinct gallery/render photos + cycle luxury template."""
    queue = load_queue()
    prev_imgs = [s.get("image", "") for s in queue["ig_post"].get("slides", [])]
    prev_layout = queue["ig_post"].get("layout_style", LAYOUT_STYLES[0])
    next_layout = LAYOUT_STYLES[(LAYOUT_STYLES.index(prev_layout) + 1) % len(LAYOUT_STYLES)] if prev_layout in LAYOUT_STYLES else LAYOUT_STYLES[0]

    angle_text = topic_angle.strip() or "14 themed gardens & The Elite Address 96 plots for Delhi NCR families"
    user_prompt = (
        f"Generate a ready-to-post Instagram Carousel (5 short slides + caption + 7-9 hashtags) for "
        f"The Elite Estate by One Prastha focusing on: '{angle_text}'.\n"
        "Return strict JSON with keys: title, slides (array of 5 objects with slide_no, eyebrow, headline, subtext), "
        "caption, hashtags (array of strings)."
    )
    res = generate_with_gemini(
        system_instruction=build_social_system_prompt(),
        user_prompt=user_prompt,
        fallback_payload={
            "title": DEFAULT_IG_POST["title"],
            "slides": DEFAULT_IG_POST["slides"],
            "caption": DEFAULT_IG_POST["caption"],
            "hashtags": DEFAULT_IG_POST["hashtags"],
        },
        api_key_override=api_key_override,
    )
    payload = res["data"]
    slides = payload.get("slides", DEFAULT_IG_POST["slides"])[:5]
    distinct_officials = pick_distinct_batch(len(slides), exclude_rels=prev_imgs)

    img_sources: list[str] = []
    for idx, slide in enumerate(slides):
        slide["slide_no"] = idx + 1
        bg_info = resolve_slide_background(
            slide,
            slide_index=idx,
            mode=image_mode,
            api_key_override=api_key_override,
            preferred_official_rel=distinct_officials[idx],
        )
        slide["image"] = bg_info["image_rel"]
        slide["image_source"] = bg_info["source"]
        img_sources.append(bg_info["source"])

    raw_caption = payload.get("caption", DEFAULT_IG_POST["caption"])
    caption_audit = audit_copy(raw_caption)
    clean_caption = caption_audit["sanitized_text"] if caption_audit["auto_fixed"] else raw_caption

    combined = clean_caption + "\n" + " ".join(
        f"{s.get('headline', '')} {s.get('subtext', '')}" for s in slides
    )
    guardrail = audit_copy(combined)

    queue["ig_post"] = {
        "id": "ig_post_01",
        "channel": "Instagram Carousel (4:5 · 5 Slides)",
        "title": payload.get("title", DEFAULT_IG_POST["title"]),
        "layout_style": next_layout,
        "slides": slides,
        "caption": clean_caption,
        "hashtags": payload.get("hashtags", DEFAULT_IG_POST["hashtags"]),
        "prompt_used": user_prompt,
        "status": "pending_approval",
        "guardrail": guardrail,
        "provider": res["provider"],
        "model": res["model"],
        "latency_ms": res["latency_ms"],
        "image_sources": list(dict.fromkeys(img_sources)),
        "updated_at": _now_iso(),
    }
    queue["audit_log"].insert(
        0,
        {
            "timestamp": _now_iso(),
            "item_id": "ig_post_01",
            "actor": f"AI Agent ({res['provider']})",
            "action": "regenerated_carousel",
            "note": f"Layout: {next_layout} | Angle: {angle_text} | Guardrail passed={guardrail['passed']}.",
        },
    )
    save_queue(queue)
    return queue


def set_custom_slide_image(slide_no: int, image_rel: str, label: str = "local_upload") -> dict[str, Any]:
    """Attach a user-uploaded or reset background image to a specific slide."""
    queue = load_queue()
    slides = queue["ig_post"]["slides"]
    if not (1 <= slide_no <= len(slides)):
        raise ValueError(f"Slide number must be 1..{len(slides)}")
    slides[slide_no - 1]["image"] = image_rel
    slides[slide_no - 1]["image_source"] = label
    queue["ig_post"]["updated_at"] = _now_iso()
    queue["audit_log"].insert(
        0,
        {
            "timestamp": _now_iso(),
            "item_id": f"ig_post_01 · slide_{slide_no}",
            "actor": "Growth Lead (UI Upload)",
            "action": "updated_slide_image",
            "note": f"Updated slide {slide_no} background ({label}: {image_rel}).",
        },
    )
    save_queue(queue)
    return queue


def _draft_single_dm(dm: dict[str, Any], api_key_override: str | None = None) -> dict[str, Any]:
    """Draft or regenerate reply for one DM using its source post context + Gemini + Guardrails."""
    user_prompt = (
        f"Draft a warm, trustworthy Instagram DM reply to {dm['sender_handle']} who sent this message "
        f"from '{dm['source_post']}':\n\"{dm['incoming_message']}\"\n"
        "Rules: Never invent plot prices or guaranteed ROI; use 'gardens' never 'greens'; "
        "cite HRERA-PKL-SNP-785-2025 & HRERA-PKL-SNP-899-2026 if approvals/RERA/trust come up; "
        "state EOI terms accurately (Rs 2 lakh queue, Rs 10 lakh assured allotment, closes 27 Dec 2026) if relevant.\n"
        "Return strict JSON with keys: intent_tag, risk_level ('high_risk_human_gate' if pricing/RERA/legal/ROI, else 'safe_bulk_eligible'), reply_text."
    )
    res = generate_with_gemini(
        system_instruction=build_social_system_prompt(),
        user_prompt=user_prompt,
        fallback_payload={
            "intent_tag": dm.get("intent_tag", "General Inquiry"),
            "risk_level": dm.get("risk_level", "high_risk_human_gate"),
            "reply_text": dm.get("reply_text") or SEED_DM_INBOX[0]["reply_text"],
        },
        api_key_override=api_key_override,
    )
    data = res["data"]
    raw_reply = data.get("reply_text", dm.get("reply_text", ""))
    guardrail = audit_copy(raw_reply)
    dm["intent_tag"] = data.get("intent_tag", dm.get("intent_tag", "Buyer Inquiry"))
    dm["risk_level"] = data.get("risk_level", dm.get("risk_level", "high_risk_human_gate"))
    dm["reply_text"] = guardrail["sanitized_text"]
    dm["guardrail"] = guardrail
    dm["provider"] = res["provider"]
    dm["model"] = res["model"]
    dm["latency_ms"] = res["latency_ms"]
    dm["status"] = "pending_approval"
    dm["updated_at"] = _now_iso()
    return dm


def regenerate_dm_reply(
    buyer_message: str = "",
    dm_id: str = "dm_01",
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Regenerate draft for a specific DM inside dm_inbox."""
    queue = load_queue()
    target = next((d for d in queue["dm_inbox"] if d["id"] == dm_id), queue["dm_inbox"][0])
    if buyer_message.strip():
        target["incoming_message"] = buyer_message.strip()
    _draft_single_dm(target, api_key_override=api_key_override)
    queue["dm_reply"] = queue["dm_inbox"][0]
    queue["audit_log"].insert(
        0,
        {
            "timestamp": _now_iso(),
            "item_id": f"{target['id']} ({target['sender_handle']})",
            "actor": f"AI Overnight DM Triage ({target['provider']})",
            "action": "regenerated_dm_draft",
            "note": f"Source: {target['source_post']} | Risk: {target['risk_level']} | Guardrail passed={target['guardrail']['passed']}.",
        },
    )
    save_queue(queue)
    return queue


def simulate_incoming_dm(
    sender_handle: str,
    source_post: str,
    incoming_message: str,
    platform: str = "Instagram",
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Simulate a new post/comment-triggered DM arriving overnight and auto-draft with Gemini."""
    queue = load_queue()
    new_dm = {
        "id": f"dm_{uuid.uuid4().hex[:5]}",
        "platform": platform or "Instagram",
        "sender_handle": sender_handle.strip() or "@new_ncr_prospect",
        "received_at": "Just Now (Simulated)",
        "source_post": source_post.strip() or "IG Carousel · Slide 1",
        "intent_tag": "New Inquiry",
        "risk_level": "high_risk_human_gate",
        "incoming_message": incoming_message.strip(),
        "reply_text": (
            "Thank you for reaching out about The Elite Estate by One Prastha in Sector 91, Sonipat! "
            "Our team would be glad to share verified project details (HRERA-PKL-SNP-785-2025 & HRERA-PKL-SNP-899-2026) "
            "and current EOI terms (Rs 2 lakh queue / Rs 10 lakh assured allotment, closing 27 Dec 2026). "
            "Reach us at info@oneprastha.com or +91-8100884008 to arrange a site walkthrough."
        ),
    }
    _draft_single_dm(new_dm, api_key_override=api_key_override)
    queue["dm_inbox"].insert(0, new_dm)
    queue["audit_log"].insert(
        0,
        {
            "timestamp": _now_iso(),
            "item_id": f"{new_dm['id']} ({new_dm['sender_handle']})",
            "actor": f"AI Overnight DM Triage ({new_dm['provider']})",
            "action": "ingested_and_drafted",
            "note": f"Post source: {new_dm['source_post']} | Tagged: {new_dm['intent_tag']} ({new_dm['risk_level']}).",
        },
    )
    save_queue(queue)
    return {"queue": queue, "created_dm_id": new_dm["id"]}


def batch_draft_pending_dms(api_key_override: str | None = None) -> dict[str, Any]:
    """Run Gemini drafting across all pending DMs in the overnight inbox (up to 4 at a time cleanly)."""
    queue = load_queue()
    pending = [d for d in queue["dm_inbox"] if d.get("status") == "pending_approval"]
    drafted_count = 0
    for dm in pending[:4]:
        _draft_single_dm(dm, api_key_override=api_key_override)
        drafted_count += 1
    queue["dm_reply"] = queue["dm_inbox"][0]
    queue["audit_log"].insert(
        0,
        {
            "timestamp": _now_iso(),
            "item_id": "overnight_dm_batch",
            "actor": "AI Batch Drafter",
            "action": "batch_refreshed",
            "note": f"Refreshed {drafted_count} pending DM drafts with live AI + Guardrails.",
        },
    )
    save_queue(queue)
    return queue


def build_dispatch_payload(item_key: str, item: dict[str, Any]) -> dict[str, Any]:
    """Construct the exact production webhook payload for IG/LinkedIn/Meta DM orchestrators."""
    if item_key == "ig_post":
        hashtags_str = " ".join(item.get("hashtags", []))
        full_caption = f"{item.get('caption', '')}\n\n{hashtags_str}".strip()
        return {
            "event": "social.post.approved",
            "sandbox_mode": True,
            "project": "The Elite Estate by One Prastha",
            "approved_by": item.get("approved_by", "Growth Lead"),
            "approved_at": item.get("updated_at"),
            "targets": {
                "instagram_graph_api": {
                    "endpoint": "POST https://graph.facebook.com/v21.0/{ig-user-id}/media",
                    "media_type": "CAROUSEL",
                    "children_slides": [
                        f"/task1/carousel/slide_{i}.png" for i in range(1, len(item.get("slides", [])) + 1)
                    ],
                    "caption": full_caption,
                },
                "linkedin_posts_api": {
                    "endpoint": "POST https://api.linkedin.com/rest/posts",
                    "author": "urn:li:organization:{one-prastha-org-id}",
                    "commentary": full_caption,
                    "lifecycleState": "PUBLISHED",
                },
            },
        }
    return {
        "event": "social.dm.approved",
        "sandbox_mode": True,
        "project": "The Elite Estate by One Prastha",
        "source_post": item.get("source_post"),
        "approved_by": item.get("approved_by", "Growth Lead"),
        "approved_at": item.get("updated_at"),
        "targets": {
            "meta_instagram_dm_api": {
                "endpoint": "POST https://graph.facebook.com/v21.0/{ig-user-id}/messages",
                "recipient": item.get("sender_handle"),
                "message_text": item.get("reply_text"),
            }
        },
    }


def _fire_webhook_if_configured(payload: dict[str, Any], webhook_override: str | None = None) -> dict[str, Any]:
    url = (webhook_override or os.getenv("APPROVAL_WEBHOOK_URL", "")).strip()
    if not url:
        return {"sent": False, "mode": "sandbox_dry_run", "status_code": None, "detail": "No webhook URL configured; queued safely in sandbox."}
    try:
        r = httpx.post(url, json=payload, timeout=8)
        return {"sent": True, "mode": "webhook_dispatched", "status_code": r.status_code, "detail": f"Webhook POST returned HTTP {r.status_code}"}
    except Exception as exc:  # noqa: BLE001
        return {"sent": False, "mode": "webhook_error", "status_code": None, "detail": str(exc)}


def decide_item(
    item_key: str,
    decision: str,
    reviewer: str = "Growth Lead",
    note: str = "",
    edited_text: str | None = None,
    webhook_url: str | None = None,
    dm_id: str | None = None,
) -> dict[str, Any]:
    """Process human approval/edit/reject decision for IG post or a specific DM."""
    if item_key not in {"ig_post", "dm_reply"}:
        raise ValueError("Invalid item_key")
    if decision not in {"approve", "request_edit", "reject"}:
        raise ValueError("Invalid decision")

    queue = load_queue()
    if item_key == "ig_post":
        item = queue["ig_post"]
    else:
        target_id = dm_id or "dm_01"
        item = next((d for d in queue["dm_inbox"] if d["id"] == target_id), queue["dm_inbox"][0])

    if edited_text is not None and edited_text.strip():
        if item_key == "ig_post":
            item["caption"] = edited_text.strip()
        else:
            item["reply_text"] = edited_text.strip()

    text_to_check = item["caption"] if item_key == "ig_post" else item["reply_text"]
    guardrail = audit_copy(text_to_check)
    item["guardrail"] = guardrail

    if decision == "approve" and not guardrail["passed"]:
        item["status"] = "blocked_by_guardrail"
        queue["audit_log"].insert(
            0,
            {
                "timestamp": _now_iso(),
                "item_id": item["id"],
                "actor": "Brand Guardrail Gate",
                "action": "blocked_approval",
                "note": "; ".join(v["detail"] for v in guardrail["violations"]),
            },
        )
        save_queue(queue)
        return queue

    status_map = {
        "approve": "approved_sandbox_queued",
        "request_edit": "changes_requested",
        "reject": "rejected",
    }
    item["status"] = status_map[decision]
    item["updated_at"] = _now_iso()
    item["approved_by"] = reviewer

    dispatch_result = None
    if decision == "approve":
        payload = build_dispatch_payload(item_key, item)
        webhook_res = _fire_webhook_if_configured(payload, webhook_override=webhook_url)
        dispatch_result = {"payload": payload, "webhook": webhook_res}
        item["last_dispatch"] = dispatch_result

    if item_key == "dm_reply" and item["id"] == queue["dm_inbox"][0]["id"]:
        queue["dm_reply"] = item

    extra = f" | {dispatch_result['webhook']['detail']}" if dispatch_result else ""
    queue["audit_log"].insert(
        0,
        {
            "timestamp": _now_iso(),
            "item_id": item.get("sender_handle", item["id"]),
            "actor": reviewer,
            "action": status_map[decision],
            "note": (note.strip() or "Verified in sandbox queue (no live publish).") + extra,
        },
    )
    save_queue(queue)
    return queue


def bulk_approve_safe_dms(
    reviewer: str = "Growth Lead",
    webhook_url: str | None = None,
) -> dict[str, Any]:
    """Approve all safe_bulk_eligible pending DMs in 1 click while holding high-risk RERA/Price DMs."""
    queue = load_queue()
    approved_handles: list[str] = []
    held_handles: list[str] = []

    for dm in queue["dm_inbox"]:
        if dm.get("status") != "pending_approval":
            continue
        if dm.get("risk_level") == "safe_bulk_eligible" and dm.get("guardrail", {}).get("passed"):
            dm["status"] = "approved_sandbox_queued"
            dm["approved_by"] = reviewer
            dm["updated_at"] = _now_iso()
            payload = build_dispatch_payload("dm_reply", dm)
            dm["last_dispatch"] = {
                "payload": payload,
                "webhook": _fire_webhook_if_configured(payload, webhook_override=webhook_url),
            }
            approved_handles.append(dm["sender_handle"])
        else:
            held_handles.append(dm["sender_handle"])

    queue["audit_log"].insert(
        0,
        {
            "timestamp": _now_iso(),
            "item_id": "overnight_dm_bulk",
            "actor": reviewer,
            "action": "bulk_approved_safe_dms",
            "note": f"Approved {len(approved_handles)} safe DMs ({', '.join(approved_handles) or 'none'}). Held {len(held_handles)} high-risk RERA/EOI DMs for manual review.",
        },
    )
    save_queue(queue)
    return {
        "queue": queue,
        "approved_count": len(approved_handles),
        "held_count": len(held_handles),
    }
