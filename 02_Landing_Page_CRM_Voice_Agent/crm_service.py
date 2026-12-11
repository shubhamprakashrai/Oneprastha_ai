"""Task 2: SQLite + CSV Lead CRM with Gemini AI Lead Scoring (Hot/Warm/Cold) & Instant Thank-You."""

from __future__ import annotations

import csv
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from shared.gemini_client import build_social_system_prompt, generate_with_gemini
from shared.guardrails import audit_copy

ROOT_DIR = Path(__file__).resolve().parent.parent
DB_PATH = ROOT_DIR / "data" / "leads_crm.db"
CSV_PATH = ROOT_DIR / "data" / "leads_crm.csv"


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create leads table if missing and seed 4 realistic NCR leads once."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                plot_size TEXT NOT NULL,
                budget TEXT NOT NULL,
                purpose TEXT DEFAULT '',
                site_visit_time TEXT DEFAULT '',
                ai_tag TEXT NOT NULL,
                ai_score INTEGER NOT NULL,
                ai_reason TEXT NOT NULL,
                thank_you_reply TEXT NOT NULL,
                guardrail_passed INTEGER DEFAULT 1,
                voice_status TEXT DEFAULT 'Not Called',
                voice_summary TEXT DEFAULT '',
                voice_transcript TEXT DEFAULT '[]',
                source TEXT DEFAULT 'Landing Page Form'
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
        if count == 0:
            seeds = [
                {
                    "id": "lead_seed_01",
                    "created_at": _now_iso(),
                    "name": "Ananya & Rajeev Malhotra",
                    "phone": "+91-98110-00101 (Sample)",
                    "plot_size": "146-179 sq yd (The Elite Address)",
                    "budget": "EOI Rs 10 Lakh (Assured Allotment)",
                    "purpose": "Self-use family home",
                    "site_visit_time": "This Saturday, 11:00 AM",
                    "ai_tag": "Hot",
                    "ai_score": 94,
                    "ai_reason": "Ready for Rs 10 lakh assured allotment EOI before 27 Dec 2026; fits ideal 32-50 NCR family profile for larger Elite Address plot.",
                    "thank_you_reply": (
                        "Namaste Ananya & Rajeev, thank you for registering your interest in The Elite Estate by One Prastha (Sector 91, Sonipat). "
                        "We have noted your preference for a 146-179 sq yd plot at The Elite Address (HRERA-PKL-SNP-899-2026) under the Rs 10 lakh assured allotment EOI window closing 27 December 2026. "
                        "Our advisor will confirm your Saturday 11:00 AM garden walkthrough shortly. For queries: +91-8100884008 / info@oneprastha.com."
                    ),
                    "voice_status": "Qualified (2m 05s)",
                    "voice_summary": "Confirmed self-use family home near Harmony Garden; ready for Rs 10L EOI; booked Saturday 11 AM site visit.",
                    "source": "Sample Seed · Landing Page",
                },
                {
                    "id": "lead_seed_02",
                    "created_at": _now_iso(),
                    "name": "Siddharth Verma",
                    "phone": "+91-98712-00202 (Sample)",
                    "plot_size": "111-145 sq yd (The Elite Address)",
                    "budget": "EOI Rs 2 Lakh (Priority Queue)",
                    "purpose": "Investment (land appreciation)",
                    "site_visit_time": "Next Sunday afternoon",
                    "ai_tag": "Warm",
                    "ai_score": 74,
                    "ai_reason": "Interested in Rs 2 lakh EOI queue for long-term land appreciation; needs RERA walkthrough and site visit confirmation.",
                    "thank_you_reply": (
                        "Hi Siddharth, thank you for exploring The Elite Estate by One Prastha in Sector 91, Sonipat. "
                        "Both phases are Haryana RERA registered (HRERA-PKL-SNP-785-2025 & HRERA-PKL-SNP-899-2026), and the Rs 2 lakh EOI queue window is open until 27 December 2026. "
                        "We have shared the verified project overview from info@oneprastha.com and will reach out to schedule your Sunday site visit."
                    ),
                    "voice_status": "Qualified (1m 48s)",
                    "voice_summary": "Long-term investment horizon; evaluating Rs 2L queue EOI for 111-145 sq yd; wants Sunday visit.",
                    "source": "Sample Seed · Landing Page",
                },
                {
                    "id": "lead_seed_03",
                    "created_at": _now_iso(),
                    "name": "Priya Nair",
                    "phone": "+91-99100-00303 (Sample)",
                    "plot_size": "90-110 sq yd (The Elite Address)",
                    "budget": "Exploring Options / Need Advisory",
                    "purpose": "Self-use / Weekend home",
                    "site_visit_time": "",
                    "ai_tag": "Warm",
                    "ai_score": 66,
                    "ai_reason": "Target 90-110 sq yd segment and clear self-use intent, but budget/EOI readiness needs advisor clarification.",
                    "thank_you_reply": (
                        "Hi Priya, warm welcome to The Elite Estate by One Prastha! "
                        "The Elite Address offers 96 exclusive plots (90 to 179 sq yd) with a dedicated 10,000 sq ft clubhouse and Harmony Garden, within a 64-acre gated township of 14 themed gardens. "
                        "Our advisor will share verified EOI & HRERA details (info@oneprastha.com) so you can decide comfortably."
                    ),
                    "voice_status": "Pending Voice Call",
                    "voice_summary": "",
                    "source": "Sample Seed · Landing Page",
                },
                {
                    "id": "lead_seed_04",
                    "created_at": _now_iso(),
                    "name": "Rohan Gupta",
                    "phone": "+91-97111-00404 (Sample)",
                    "plot_size": "Residences / Larger Plot Inquiry",
                    "budget": "Exploring Options / Need Advisory",
                    "purpose": "",
                    "site_visit_time": "",
                    "ai_tag": "Cold",
                    "ai_score": 41,
                    "ai_reason": "Early-stage research without EOI readiness or visit timeline yet; nurture with garden & HRERA trust series.",
                    "thank_you_reply": (
                        "Hi Rohan, thank you for your interest in The Elite Estate by One Prastha (Sector 91, Sonipat). "
                        "Whenever you're ready to explore our 64-acre World of Gardens (HRERA-PKL-SNP-785-2025 & HRERA-PKL-SNP-899-2026), "
                        "our team at +91-8100884008 / info@oneprastha.com is happy to share the official masterplan."
                    ),
                    "voice_status": "Not Called",
                    "voice_summary": "",
                    "source": "Sample Seed · Landing Page",
                },
            ]
            for s in seeds:
                conn.execute(
                    """
                    INSERT INTO leads (
                        id, created_at, name, phone, plot_size, budget, purpose, site_visit_time,
                        ai_tag, ai_score, ai_reason, thank_you_reply, guardrail_passed,
                        voice_status, voice_summary, voice_transcript, source
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, '[]', ?)
                    """,
                    (
                        s["id"], s["created_at"], s["name"], s["phone"], s["plot_size"],
                        s["budget"], s["purpose"], s["site_visit_time"], s["ai_tag"],
                        s["ai_score"], s["ai_reason"], s["thank_you_reply"],
                        s["voice_status"], s["voice_summary"], s["source"],
                    ),
                )
        conn.commit()
    export_csv_file()


def export_csv_file() -> Path:
    """Sync SQLite leads table to data/leads_crm.csv automatically."""
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = list_leads()
    fieldnames = [
        "id", "created_at", "name", "phone", "plot_size", "budget",
        "purpose", "site_visit_time", "ai_tag", "ai_score", "ai_reason",
        "voice_status", "voice_summary", "thank_you_reply", "source",
    ]
    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})
    return CSV_PATH


def list_leads() -> list[dict[str, Any]]:
    """Return all leads newest first."""
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM leads ORDER BY rowid DESC").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        try:
            item["voice_transcript"] = json.loads(item.get("voice_transcript") or "[]")
        except Exception:
            item["voice_transcript"] = []
        result.append(item)
    return result


def get_lead(lead_id: str) -> dict[str, Any] | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
    if not row:
        return None
    item = dict(row)
    try:
        item["voice_transcript"] = json.loads(item.get("voice_transcript") or "[]")
    except Exception:
        item["voice_transcript"] = []
    return item


def _deterministic_score_lead(
    name: str, plot_size: str, budget: str, purpose: str = "", site_visit_time: str = ""
) -> dict[str, Any]:
    b = budget.lower()
    p = purpose.lower()
    score = 45
    if "10 lakh" in b or "assured" in b:
        score += 38
    elif "2 lakh" in b or "queue" in b:
        score += 24
    if "146" in plot_size or "179" in plot_size or "residences" in plot_size.lower():
        score += 8
    elif "111" in plot_size or "90" in plot_size:
        score += 6
    if "self" in p or "home" in p or "family" in p:
        score += 6
    elif "invest" in p:
        score += 4
    if site_visit_time.strip():
        score += 8

    score = min(98, max(25, score))
    tag = "Hot" if score >= 80 else ("Warm" if score >= 58 else "Cold")
    reason = (
        f"Tagged {tag} ({score}/100) based on budget/EOI tier ('{budget}'), "
        f"plot preference ('{plot_size}')"
        + (f", and visit slot ('{site_visit_time}')." if site_visit_time.strip() else ".")
    )
    thank_you = (
        f"Namaste {name}, thank you for sharing your interest in The Elite Estate by One Prastha "
        f"(Sector 91, Sonipat). We have noted your interest in {plot_size} ({budget}). "
        "Both phases are Haryana RERA registered (HRERA-PKL-SNP-785-2025 & HRERA-PKL-SNP-899-2026), "
        "and our EOI window is open until 27 December 2026. "
        "Our advisor will reach out from +91-8100884008 / info@oneprastha.com with official details "
        "for our 14 themed gardens township."
    )
    return {
        "ai_tag": tag,
        "ai_score": score,
        "ai_reason": reason,
        "thank_you_reply": thank_you,
    }


def score_and_draft_thank_you(
    name: str,
    phone: str,
    plot_size: str,
    budget: str,
    purpose: str = "",
    site_visit_time: str = "",
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Use Gemini 3.5 Flash to tag Hot/Warm/Cold and draft instant brand-safe thank-you reply."""
    fallback = _deterministic_score_lead(name, plot_size, budget, purpose, site_visit_time)
    user_prompt = (
        "Score this real estate inquiry for The Elite Estate by One Prastha (Sector 91, Sonipat) "
        "and draft an instant, warm, trustworthy WhatsApp/Email thank-you reply.\n"
        f"Lead Data: Name={name}, PlotSize={plot_size}, Budget/EOI={budget}, "
        f"Purpose={purpose or 'Not specified'}, SiteVisit={site_visit_time or 'Not scheduled yet'}.\n"
        "Scoring rubric: Hot (80-100) if Rs 10L EOI assured allotment or Rs 2L EOI + clear visit time; "
        "Warm (55-79) if Rs 2L EOI or specific plot size; Cold (<55) if just exploring with no timeline.\n"
        "Rules: Say 'gardens' never 'greens'. Never invent plot prices. Mention relevant HRERA ID(s) accurately.\n"
        "Return strict JSON with keys: ai_tag ('Hot'|'Warm'|'Cold'), ai_score (int 0-100), ai_reason (1-2 sentences), thank_you_reply."
    )
    res = generate_with_gemini(
        system_instruction=build_social_system_prompt(),
        user_prompt=user_prompt,
        fallback_payload=fallback,
        api_key_override=api_key_override,
        fast_mode=True,
    )
    data = res["data"]
    tag = data.get("ai_tag", fallback["ai_tag"])
    if tag not in {"Hot", "Warm", "Cold"}:
        tag = fallback["ai_tag"]
    try:
        score = int(data.get("ai_score", fallback["ai_score"]))
    except Exception:
        score = fallback["ai_score"]

    raw_ty = data.get("thank_you_reply", fallback["thank_you_reply"])
    guardrail = audit_copy(raw_ty)
    return {
        "ai_tag": tag,
        "ai_score": max(0, min(100, score)),
        "ai_reason": data.get("ai_reason", fallback["ai_reason"]),
        "thank_you_reply": guardrail["sanitized_text"],
        "guardrail_passed": guardrail["passed"],
        "provider": res["provider"],
        "model": res["model"],
        "latency_ms": res["latency_ms"],
    }


def create_lead(
    name: str,
    phone: str,
    plot_size: str,
    budget: str,
    purpose: str = "",
    site_visit_time: str = "",
    webhook_url: str | None = None,
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Create a lead in SQLite + CSV, score with AI, and optionally notify Sheet/CRM webhook."""
    init_db()
    scored = score_and_draft_thank_you(
        name=name,
        phone=phone,
        plot_size=plot_size,
        budget=budget,
        purpose=purpose,
        site_visit_time=site_visit_time,
        api_key_override=api_key_override,
    )
    lead_id = f"lead_{uuid.uuid4().hex[:8]}"
    created_at = _now_iso()
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO leads (
                id, created_at, name, phone, plot_size, budget, purpose, site_visit_time,
                ai_tag, ai_score, ai_reason, thank_you_reply, guardrail_passed,
                voice_status, voice_summary, voice_transcript, source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Ready for Demo Call', '', '[]', 'Landing Page Form')
            """,
            (
                lead_id, created_at, name.strip(), phone.strip(), plot_size.strip(),
                budget.strip(), purpose.strip(), site_visit_time.strip(),
                scored["ai_tag"], scored["ai_score"], scored["ai_reason"],
                scored["thank_you_reply"], 1 if scored["guardrail_passed"] else 0,
            ),
        )
        conn.commit()
    export_csv_file()

    webhook_status = {"sent": False, "mode": "local_sqlite_csv_only"}
    url = (webhook_url or os.getenv("CRM_WEBHOOK_URL", "")).strip()
    if url:
        try:
            r = httpx.post(
                url,
                json={
                    "event": "crm.lead.created",
                    "lead_id": lead_id,
                    "name": name,
                    "plot_size": plot_size,
                    "budget": budget,
                    "ai_tag": scored["ai_tag"],
                    "ai_score": scored["ai_score"],
                },
                timeout=6,
            )
            webhook_status = {"sent": True, "mode": "webhook_dispatched", "status_code": r.status_code}
        except Exception as exc:  # noqa: BLE001
            webhook_status = {"sent": False, "mode": "webhook_error", "detail": str(exc)}

    lead = get_lead(lead_id)
    return {"lead": lead, "ai_meta": scored, "webhook": webhook_status}


def rescore_lead(lead_id: str, api_key_override: str | None = None) -> dict[str, Any]:
    """Re-run Gemini AI scoring on an existing lead."""
    lead = get_lead(lead_id)
    if not lead:
        raise ValueError("Lead not found")
    scored = score_and_draft_thank_you(
        name=lead["name"],
        phone=lead["phone"],
        plot_size=lead["plot_size"],
        budget=lead["budget"],
        purpose=lead.get("purpose", ""),
        site_visit_time=lead.get("site_visit_time", ""),
        api_key_override=api_key_override,
    )
    with _connect() as conn:
        conn.execute(
            """
            UPDATE leads SET ai_tag = ?, ai_score = ?, ai_reason = ?, thank_you_reply = ?, guardrail_passed = ?
            WHERE id = ?
            """,
            (
                scored["ai_tag"], scored["ai_score"], scored["ai_reason"],
                scored["thank_you_reply"], 1 if scored["guardrail_passed"] else 0, lead_id,
            ),
        )
        conn.commit()
    export_csv_file()
    return {"lead": get_lead(lead_id), "ai_meta": scored}


def update_lead_after_voice_call(
    lead_id: str,
    extracted: dict[str, Any],
    transcript: list[dict[str, str]],
    duration_label: str = "Completed",
) -> dict[str, Any]:
    """Save voice call qualification results back into SQLite CRM and re-tag Hot/Warm/Cold."""
    lead = get_lead(lead_id)
    if not lead:
        raise ValueError("Lead not found")

    plot_size = (extracted.get("plot_size") or lead["plot_size"]).strip()
    budget = (extracted.get("budget") or lead["budget"]).strip()
    purpose = (extracted.get("purpose") or lead.get("purpose") or "").strip()
    visit_time = (extracted.get("site_visit_time") or lead.get("site_visit_time") or "").strip()

    scored = _deterministic_score_lead(lead["name"], plot_size, budget, purpose, visit_time)
    summary = (
        f"Plot: {plot_size} | Budget/EOI: {budget} | "
        f"Purpose: {purpose or 'TBD'} | Visit: {visit_time or 'TBD'}"
    )
    with _connect() as conn:
        conn.execute(
            """
            UPDATE leads SET
                plot_size = ?, budget = ?, purpose = ?, site_visit_time = ?,
                ai_tag = ?, ai_score = ?, ai_reason = ?,
                voice_status = ?, voice_summary = ?, voice_transcript = ?
            WHERE id = ?
            """,
            (
                plot_size, budget, purpose, visit_time,
                scored["ai_tag"], scored["ai_score"], scored["ai_reason"],
                duration_label, summary, json.dumps(transcript, ensure_ascii=False),
                lead_id,
            ),
        )
        conn.commit()
    export_csv_file()
    return get_lead(lead_id) or lead

