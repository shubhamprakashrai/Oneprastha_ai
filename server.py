"""Unified FastAPI server for The Elite Estate by One Prastha AI Growth Suite."""

from __future__ import annotations

import csv
import importlib.util
import io
import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.gemini_client import get_gemini_status
from shared.guardrails import audit_copy
from shared.image_engine import save_uploaded_slide_image


def _load_module(name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(name, str(file_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module {name} from {file_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


agent_service = _load_module(
    "agent_service",
    ROOT_DIR / "01_Social_Media_AI_Agent" / "agent_service.py",
)
carousel_renderer = _load_module(
    "carousel_renderer",
    ROOT_DIR / "01_Social_Media_AI_Agent" / "carousel_renderer.py",
)
crm_service = _load_module(
    "crm_service",
    ROOT_DIR / "02_Landing_Page_CRM_Voice_Agent" / "crm_service.py",
)
voice_service = _load_module(
    "voice_service",
    ROOT_DIR / "02_Landing_Page_CRM_Voice_Agent" / "voice_service.py",
)
reel_builder = _load_module(
    "reel_builder",
    ROOT_DIR / "03_Build_My_Holiday_Ghar_Reel" / "reel_builder.py",
)

app = FastAPI(title="One Prastha · AI Growth Suite", version="1.0.0")

app.mount("/assets", StaticFiles(directory=str(ROOT_DIR / "assets")), name="assets")
app.mount(
    "/reel-assets",
    StaticFiles(directory=str(ROOT_DIR / "03_Build_My_Holiday_Ghar_Reel" / "assets")),
    name="reel_assets",
)
app.mount(
    "/task1/carousel",
    StaticFiles(directory=str(ROOT_DIR / "01_Social_Media_AI_Agent" / "outputs" / "carousel")),
    name="task1_carousel",
)


def _ensure_carousel_rendered() -> None:
    queue = agent_service.load_queue()
    carousel_dir = ROOT_DIR / "01_Social_Media_AI_Agent" / "outputs" / "carousel"
    if not (carousel_dir / "slide_1.png").exists():
        carousel_renderer.render_carousel_slides(
            queue["ig_post"]["slides"],
            layout_style=queue["ig_post"].get("layout_style", "editorial_bottom"),
        )


@app.on_event("startup")
def on_startup() -> None:
    _ensure_carousel_rendered()
    crm_service.init_db()


@app.get("/", response_class=HTMLResponse)
def hub_page() -> FileResponse:
    return FileResponse(ROOT_DIR / "index.html")


@app.get("/task1/architecture", response_class=HTMLResponse)
def task1_architecture() -> FileResponse:
    return FileResponse(ROOT_DIR / "01_Social_Media_AI_Agent" / "architecture_one_pager.html")


@app.get("/task1/workspace", response_class=HTMLResponse)
def task1_workspace() -> FileResponse:
    _ensure_carousel_rendered()
    return FileResponse(ROOT_DIR / "01_Social_Media_AI_Agent" / "approval_dashboard.html")


@app.get("/api/task1/state")
def get_task1_state() -> dict:
    _ensure_carousel_rendered()
    return {
        "queue": agent_service.load_queue(),
        "gemini": get_gemini_status(),
    }


class RegenIGRequest(BaseModel):
    topic_angle: str = ""
    image_mode: str = "auto"
    api_key: Optional[str] = None


@app.post("/api/task1/regenerate-ig")
def api_regenerate_ig(req: RegenIGRequest) -> dict:
    queue = agent_service.regenerate_ig_post(
        topic_angle=req.topic_angle,
        image_mode=req.image_mode,
        api_key_override=req.api_key,
    )
    carousel_renderer.render_carousel_slides(
        queue["ig_post"]["slides"],
        layout_style=queue["ig_post"].get("layout_style", "editorial_bottom"),
    )
    return {"queue": queue, "gemini": get_gemini_status()}


@app.post("/api/task1/upload-slide-image")
async def api_upload_slide_image(
    slide_no: int = Form(...),
    file: UploadFile = File(...),
) -> dict:
    raw = await file.read()
    if not raw or len(raw) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be non-empty and under 10 MB.")
    try:
        rel_path = save_uploaded_slide_image(raw, file.filename or "upload.png", slide_no)
        queue = agent_service.set_custom_slide_image(slide_no, rel_path, label="local_upload")
        carousel_renderer.render_carousel_slides(
            queue["ig_post"]["slides"],
            layout_style=queue["ig_post"].get("layout_style", "editorial_bottom"),
        )
        return {"queue": queue, "gemini": get_gemini_status()}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Invalid image file: {exc}") from exc


class ResetSlideRequest(BaseModel):
    slide_no: int


@app.post("/api/task1/reset-slide-image")
def api_reset_slide_image(req: ResetSlideRequest) -> dict:
    defaults = [
        "official/elite-gate.webp",
        "official/centre-court.webp",
        "official/villa-2.webp",
        "official/club-evening.webp",
        "official/aerial.webp",
    ]
    rel = defaults[(req.slide_no - 1) % len(defaults)]
    queue = agent_service.set_custom_slide_image(req.slide_no, rel, label="official_verified_render")
    carousel_renderer.render_carousel_slides(
        queue["ig_post"]["slides"],
        layout_style=queue["ig_post"].get("layout_style", "editorial_bottom"),
    )
    return {"queue": queue, "gemini": get_gemini_status()}


class RegenDMRequest(BaseModel):
    buyer_message: str = ""
    dm_id: str = "dm_01"
    api_key: Optional[str] = None


@app.post("/api/task1/regenerate-dm")
def api_regenerate_dm(req: RegenDMRequest) -> dict:
    queue = agent_service.regenerate_dm_reply(
        buyer_message=req.buyer_message,
        dm_id=req.dm_id,
        api_key_override=req.api_key,
    )
    return {"queue": queue, "gemini": get_gemini_status()}


class BatchDMRequest(BaseModel):
    api_key: Optional[str] = None


@app.post("/api/task1/batch-draft-dms")
def api_batch_draft_dms(req: BatchDMRequest) -> dict:
    queue = agent_service.batch_draft_pending_dms(api_key_override=req.api_key)
    return {"queue": queue, "gemini": get_gemini_status()}


class SimulateDMRequest(BaseModel):
    platform: str = "Instagram"
    sender_handle: str = "@ncr_family_buyer"
    source_post: str = "Comment-to-DM Trigger: 'GARDENS'"
    incoming_message: str
    api_key: Optional[str] = None


@app.post("/api/task1/simulate-dm")
def api_simulate_dm(req: SimulateDMRequest) -> dict:
    res = agent_service.simulate_incoming_dm(
        sender_handle=req.sender_handle,
        source_post=req.source_post,
        incoming_message=req.incoming_message,
        platform=req.platform,
        api_key_override=req.api_key,
    )
    return {**res, "gemini": get_gemini_status()}


class BulkApproveRequest(BaseModel):
    reviewer: str = "Growth Lead"
    webhook_url: Optional[str] = None


@app.post("/api/task1/bulk-approve-safe-dms")
def api_bulk_approve_safe_dms(req: BulkApproveRequest) -> dict:
    res = agent_service.bulk_approve_safe_dms(
        reviewer=req.reviewer,
        webhook_url=req.webhook_url,
    )
    return {**res, "gemini": get_gemini_status()}


class DecideRequest(BaseModel):
    item_key: str
    decision: str
    reviewer: str = "Growth Lead"
    note: str = ""
    edited_text: Optional[str] = None
    webhook_url: Optional[str] = None
    dm_id: Optional[str] = None


@app.post("/api/task1/decide")
def api_decide(req: DecideRequest) -> dict:
    queue = agent_service.decide_item(
        item_key=req.item_key,
        decision=req.decision,
        reviewer=req.reviewer,
        note=req.note,
        edited_text=req.edited_text,
        webhook_url=req.webhook_url,
        dm_id=req.dm_id,
    )
    return {"queue": queue, "gemini": get_gemini_status()}


class AuditRequest(BaseModel):
    text: str


@app.post("/api/task1/audit")
def api_audit(req: AuditRequest) -> dict:
    return audit_copy(req.text)


@app.get("/api/task1/export-csv")
def export_audit_csv() -> StreamingResponse:
    queue = agent_service.load_queue()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Timestamp", "Item ID", "Actor", "Action", "Note"])
    for row in queue.get("audit_log", []):
        writer.writerow([
            row.get("timestamp", ""),
            row.get("item_id", ""),
            row.get("actor", ""),
            row.get("action", ""),
            row.get("note", ""),
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=task1_approval_audit.csv"},
    )


# ==================== TASK 2: LANDING PAGE + LEAD CRM + AI VOICE AGENT ====================


@app.get("/task2/landing", response_class=HTMLResponse)
def task2_landing() -> FileResponse:
    return FileResponse(ROOT_DIR / "02_Landing_Page_CRM_Voice_Agent" / "landing.html")


@app.get("/task2/crm", response_class=HTMLResponse)
def task2_crm() -> FileResponse:
    crm_service.init_db()
    return FileResponse(ROOT_DIR / "02_Landing_Page_CRM_Voice_Agent" / "crm.html")


@app.get("/task2/voice", response_class=HTMLResponse)
def task2_voice() -> FileResponse:
    crm_service.init_db()
    return FileResponse(ROOT_DIR / "02_Landing_Page_CRM_Voice_Agent" / "voice_agent.html")


@app.get("/api/task2/leads")
def api_list_leads() -> dict:
    crm_service.init_db()
    return {"leads": crm_service.list_leads()}


class CreateLeadRequest(BaseModel):
    name: str
    phone: str
    plot_size: str
    budget: str
    purpose: str = ""
    site_visit_time: str = ""
    webhook_url: Optional[str] = None
    api_key: Optional[str] = None


@app.post("/api/task2/leads")
def api_create_lead(req: CreateLeadRequest) -> dict:
    return crm_service.create_lead(
        name=req.name,
        phone=req.phone,
        plot_size=req.plot_size,
        budget=req.budget,
        purpose=req.purpose,
        site_visit_time=req.site_visit_time,
        webhook_url=req.webhook_url,
        api_key_override=req.api_key,
    )


@app.post("/api/task2/leads/{lead_id}/rescore")
def api_rescore_lead(lead_id: str) -> dict:
    try:
        return crm_service.rescore_lead(lead_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


class VoiceTurnRequest(BaseModel):
    lead_name: str = "Guest"
    user_utterance: str
    transcript: list[dict[str, str]] = []
    current_extracted: dict = {}
    api_key: Optional[str] = None


@app.post("/api/task2/voice-turn")
def api_voice_turn(req: VoiceTurnRequest) -> dict:
    return voice_service.process_voice_turn(
        lead_name=req.lead_name,
        user_utterance=req.user_utterance,
        transcript=req.transcript,
        current_extracted=req.current_extracted,
        api_key_override=req.api_key,
    )


class VoiceCompleteRequest(BaseModel):
    extracted: dict
    transcript: list[dict[str, str]] = []
    duration_label: str = "Qualified"


@app.post("/api/task2/leads/{lead_id}/voice-complete")
def api_voice_complete(lead_id: str, req: VoiceCompleteRequest) -> dict:
    try:
        updated = crm_service.update_lead_after_voice_call(
            lead_id=lead_id,
            extracted=req.extracted,
            transcript=req.transcript,
            duration_label=req.duration_label,
        )
        return {"lead": updated}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/task2/vapi-config")
def api_vapi_config() -> dict:
    return voice_service.get_vapi_export_config()


@app.post("/api/task2/vapi-webhook")
def api_vapi_webhook(payload: dict) -> dict:
    """Receive end-of-call structured report from Vapi/Retell in production."""
    lead_id = payload.get("lead_id")
    extracted = payload.get("structuredData", {})
    transcript = payload.get("transcript", [])
    if lead_id:
        updated = crm_service.update_lead_after_voice_call(
            lead_id=lead_id,
            extracted=extracted,
            transcript=transcript,
            duration_label="Vapi Webhook Synced",
        )
        return {"ok": True, "lead": updated}
    return {"ok": True, "received": True}


@app.get("/api/task2/export-csv")
def api_export_crm_csv() -> FileResponse:
    path = crm_service.export_csv_file()
    return FileResponse(path, media_type="text/csv", filename="oneprastha_leads_crm.csv")


# ==================== TASK 3: AI REEL + PRESENTATION DECK ====================


@app.get("/task3/reel", response_class=HTMLResponse)
def task3_reel_page() -> FileResponse:
    return FileResponse(ROOT_DIR / "03_Build_My_Holiday_Ghar_Reel" / "reel_viewer.html")


@app.get("/task3/reel-video")
def task3_reel_video() -> FileResponse:
    mp4 = ROOT_DIR / "03_Build_My_Holiday_Ghar_Reel" / "outputs" / "build_my_holiday_ghar_reel.mp4"
    if not mp4.exists():
        reel_builder.build_reel()
    return FileResponse(mp4, media_type="video/mp4", filename="build_my_holiday_ghar_reel.mp4")


@app.get("/api/task3/state")
def api_task3_state() -> dict:
    from shared.image_engine import list_verified_official_pool

    return {
        "config": reel_builder.load_config(),
        "voices": reel_builder.VOICES,
        "presets": {k: v["label"] for k, v in reel_builder.STORY_PRESETS.items()},
        "official_pool": [f"assets/{p}" for p in list_verified_official_pool()],
    }


class PresetReq(BaseModel):
    preset_key: str


@app.post("/api/task3/apply-preset")
def api_task3_preset(req: PresetReq) -> dict:
    try:
        return {"config": reel_builder.apply_preset(req.preset_key)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/task3/upload-scene-image")
async def api_task3_upload_scene(
    scene_idx: int = Form(...),
    file: UploadFile = File(...),
) -> dict:
    raw = await file.read()
    if not raw or len(raw) > 12 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be non-empty and under 12 MB.")
    try:
        cfg = reel_builder.save_uploaded_scene_image(scene_idx, raw, file.filename or "scene.jpg")
        return {"config": cfg}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"Invalid image: {exc}") from exc


class WebSearchReq(BaseModel):
    query: str


@app.post("/api/task3/search-web-images")
def api_task3_web_search(req: WebSearchReq) -> dict:
    return {"results": reel_builder.search_web_images(req.query)}


class SetSceneImgReq(BaseModel):
    scene_idx: int
    image_url_or_rel: str
    label: str = ""


@app.post("/api/task3/set-scene-image")
def api_task3_set_scene_image(req: SetSceneImgReq) -> dict:
    try:
        cfg = reel_builder.set_scene_image_from_url_or_asset(
            req.scene_idx, req.image_url_or_rel, req.label
        )
        return {"config": cfg}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class GenScriptReq(BaseModel):
    concept: str
    api_key: Optional[str] = None


@app.post("/api/task3/generate-script")
def api_task3_generate_script(req: GenScriptReq) -> dict:
    return reel_builder.generate_script_with_gemini(req.concept, api_key_override=req.api_key)


@app.post("/api/task3/hook-variants")
def api_task3_hook_variants() -> dict:
    return reel_builder.generate_hook_variants()


@app.get("/api/system/health")
def api_system_health() -> dict:
    from datetime import date
    import imageio_ffmpeg

    crm_service.init_db()
    leads = crm_service.list_leads()
    eoi_10l = sum(1 for l in leads if "10 lakh" in (l.get("budget") or "").lower())
    eoi_2l = sum(1 for l in leads if "2 lakh" in (l.get("budget") or "").lower())
    visits = sum(1 for l in leads if (l.get("site_visit_time") or "").strip())
    days_left = max(0, (date(2026, 12, 27) - date.today()).days)

    guardrail_ok = not audit_copy("Lush greens at Rs 1.5 Cr")["passed"] and audit_copy("14 themed gardens")["passed"]
    reel_exists = (ROOT_DIR / "03_Build_My_Holiday_Ghar_Reel" / "outputs" / "build_my_holiday_ghar_reel.mp4").exists()

    return {
        "gemini": get_gemini_status(),
        "guardrails_active": guardrail_ok,
        "sqlite_leads_count": len(leads),
        "eoi_10l_count": eoi_10l,
        "eoi_2l_count": eoi_2l,
        "visits_booked": visits,
        "eoi_days_left": days_left,
        "ffmpeg_ready": bool(imageio_ffmpeg.get_ffmpeg_exe()),
        "reel_mp4_ready": reel_exists,
    }


class RebuildReelReq(BaseModel):
    voice_id: Optional[str] = None
    music_mood: Optional[str] = None
    voiceover_script: Optional[str] = None
    scenes: Optional[list[dict]] = None
    endcard_title: Optional[str] = None
    endcard_cta: Optional[str] = None


@app.post("/api/task3/rebuild")
def api_task3_rebuild(req: Optional[RebuildReelReq] = None) -> dict:
    override: dict = {}
    if req is not None:
        if req.voice_id:
            override["voice_id"] = req.voice_id
        if req.music_mood:
            override["music_mood"] = req.music_mood
        if req.voiceover_script is not None:
            override["voiceover_script"] = req.voiceover_script
        if req.scenes is not None:
            override["scenes"] = req.scenes
        if req.endcard_title is not None:
            override["endcard_title"] = req.endcard_title
        if req.endcard_cta is not None:
            override["endcard_cta"] = req.endcard_cta
    mp4 = reel_builder.build_reel(override or None)
    return {"ok": True, "size_bytes": mp4.stat().st_size, "config": reel_builder.load_config()}


@app.get("/presentation", response_class=HTMLResponse)
def presentation_page() -> FileResponse:
    return FileResponse(ROOT_DIR / "04_Presentation_Deck" / "presentation.html")

