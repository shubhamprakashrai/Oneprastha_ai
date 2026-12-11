"""Task 3: Cinematic AI Reel Studio ('Build My Holiday Ghar') — 1080x1920 Vertical MP4."""

from __future__ import annotations

import asyncio
import json
import math
import subprocess
import sys
import textwrap
import uuid
import wave
from pathlib import Path
from typing import Any

import edge_tts
import httpx
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from shared.gemini_client import build_social_system_prompt, generate_with_gemini
from shared.guardrails import audit_copy
from shared.image_engine import list_verified_official_pool

REEL_DIR = Path(__file__).resolve().parent
ASSETS_DIR = REEL_DIR / "assets"
CUSTOM_ASSETS_DIR = ASSETS_DIR / "custom"
WEB_ASSETS_DIR = ASSETS_DIR / "web"
OUT_DIR = REEL_DIR / "outputs"
OFFICIAL_DIR = ROOT_DIR / "assets" / "official"
CONFIG_PATH = ROOT_DIR / "data" / "task3_reel_config.json"

FOREST = (31, 51, 36)
GOLD = (215, 173, 108)
IVORY = (248, 246, 240)
WHITE = (255, 255, 255)

VOICES = [
    {"id": "en-IN-NeerjaNeural", "label": "Neerja · Warm Female (Indian English / Hinglish)"},
    {"id": "en-IN-PrabhatNeural", "label": "Prabhat · Calm Male (Indian English / Hinglish)"},
    {"id": "hi-IN-SwaraNeural", "label": "Swara · Expressive Female (Hindi / Hinglish)"},
    {"id": "hi-IN-MadhurNeural", "label": "Madhur · Trustworthy Male (Hindi / Hinglish)"},
]

STORY_PRESETS: dict[str, dict[str, Any]] = {
    "delhi_sonipat": {
        "label": "Delhi Traffic → Sonipat Gardens (Default)",
        "voiceover_script": (
            "Tired of renting someone else's weekend escape? "
            "Close your eyes to Delhi's traffic and rush. "
            "Now imagine waking up to quiet mornings, surrounded by fourteen themed gardens at The Elite Estate in Sector 91, Sonipat. "
            "Ninety-six exclusive plots at The Elite Address, your own clubhouse, organic farming, and HRERA verified peace of mind — "
            "with Expression of Interest open till twenty-seven December. "
            "Build My Holiday Ghar. We help you own the land."
        ),
        "scenes": [
            {
                "id": "scene_1",
                "eyebrow": "6:30 PM · DELHI NCR",
                "caption": "Tired of renting someone else's weekend escape?",
                "image": "03_Build_My_Holiday_Ghar_Reel/assets/scene1_delhi_traffic.jpg",
                "source_label": "AI Scene (Delhi Traffic)",
                "duration": 3.5,
            },
            {
                "id": "scene_2",
                "eyebrow": "CLOSE YOUR EYES TO THE RUSH",
                "caption": "Imagine waking up in silence — on land that is truly yours.",
                "image": "03_Build_My_Holiday_Ghar_Reel/assets/scene2_balcony_calm.jpg",
                "source_label": "AI Scene (Morning Calm)",
                "duration": 4.5,
            },
            {
                "id": "scene_3",
                "eyebrow": "SECTOR 91, SONIPAT · 64 ACRES",
                "caption": "Welcome to The Elite Estate — 14 themed gardens & Harmony Garden.",
                "image": "assets/official/centre-court.webp",
                "source_label": "Official Render (Centre Court)",
                "duration": 5.5,
            },
            {
                "id": "scene_4",
                "eyebrow": "THE ELITE ADDRESS · 96 PLOTS",
                "caption": "Own a 90 to 179 sq yd plot — build your holiday ghar at your pace.",
                "image": "assets/official/villa-2.webp",
                "source_label": "Official Render (Villa Plot)",
                "duration": 5.0,
            },
            {
                "id": "scene_5",
                "eyebrow": "WITHIN REACH · HRERA REGISTERED",
                "caption": "10,000 sq ft clubhouse · EOI till 27 Dec 2026 (Rs 2L queue / Rs 10L assured).",
                "image": "assets/official/club-evening.webp",
                "source_label": "Official Render (Clubhouse)",
                "duration": 4.5,
            },
        ],
    },
    "gurgaon_goa": {
        "label": "Gurgaon Balcony → Own Holiday Land Escape",
        "voiceover_script": (
            "Standing on a noisy Gurgaon balcony, dreaming of a real escape? "
            "Close your eyes to the city glass and concrete. "
            "What if your family didn't just book holiday stays, but actually owned the land for one? "
            "At The Elite Estate in Sector 91, Sonipat, fourteen themed gardens and ninety-six private plots at The Elite Address bring that freedom close to home — "
            "HRERA registered, with Expression of Interest open till twenty-seven December. "
            "Build My Holiday Ghar. We help you own the land."
        ),
        "scenes": [
            {
                "id": "scene_1",
                "eyebrow": "GURGAON BALCONY · FRIDAY EVENING",
                "caption": "Close your eyes to the city noise and endless glass.",
                "image": "03_Build_My_Holiday_Ghar_Reel/assets/scene2_balcony_calm.jpg",
                "source_label": "AI Scene (Balcony)",
                "duration": 4.0,
            },
            {
                "id": "scene_2",
                "eyebrow": "OPEN HORIZONS",
                "caption": "Feel the freedom of an open sky and your own piece of earth.",
                "image": "assets/official/aerial.webp",
                "source_label": "Official Render (Aerial)",
                "duration": 4.5,
            },
            {
                "id": "scene_3",
                "eyebrow": "THE ELITE ESTATE · 14 THEMED GARDENS",
                "caption": "Walk out into Harmony Garden, organic farms & shaded avenues.",
                "image": "assets/official/centre-court.webp",
                "source_label": "Official Render (Garden)",
                "duration": 5.5,
            },
            {
                "id": "scene_4",
                "eyebrow": "90 TO 179 SQ YD PLOTS",
                "caption": "Just 96 plots at The Elite Address with a 10,000 sq ft clubhouse.",
                "image": "assets/official/villa-2.webp",
                "source_label": "Official Render (Plot)",
                "duration": 4.5,
            },
            {
                "id": "scene_5",
                "eyebrow": "HRERA VERIFIED · EOI TILL 27 DEC",
                "caption": "Rs 2 lakh queue · Rs 10 lakh assured allotment — within reach.",
                "image": "assets/official/elite-gate.webp",
                "source_label": "Official Render (Gate)",
                "duration": 4.5,
            },
        ],
    },
    "noida_morning": {
        "label": "Noida Morning Coffee → Mist Over Your Land",
        "voiceover_script": (
            "Morning coffee in Noida tastes different when you dream of open space. "
            "Imagine stepping out not to traffic horns, but to fresh morning air over your own land. "
            "Just an easy drive away in Sector 91, Sonipat, The Elite Estate spans sixty-four acres of fourteen themed gardens, milk booths, and gated 24/7 care. "
            "With ninety-six plots at The Elite Address and Expression of Interest open till twenty-seven December — "
            "Build My Holiday Ghar. We help you own the land."
        ),
        "scenes": [
            {
                "id": "scene_1",
                "eyebrow": "7:00 AM · NOIDA KITCHEN",
                "caption": "Morning coffee hits different when you crave open skies.",
                "image": "03_Build_My_Holiday_Ghar_Reel/assets/scene2_balcony_calm.jpg",
                "source_label": "AI Scene (Morning Coffee)",
                "duration": 4.0,
            },
            {
                "id": "scene_2",
                "eyebrow": "45 MINUTES FROM DELHI",
                "caption": "Trade concrete lanes for 14 themed gardens & morning mist.",
                "image": "assets/official/gallery/gal_02.webp",
                "source_label": "Official Gallery (gal_02)",
                "duration": 4.5,
            },
            {
                "id": "scene_3",
                "eyebrow": "THE ELITE ESTATE · 64 ACRES",
                "caption": "Harmony Garden, organic farming, milk booths & 24/7 CCTV care.",
                "image": "assets/official/centre-court.webp",
                "source_label": "Official Render (Gardens)",
                "duration": 5.5,
            },
            {
                "id": "scene_4",
                "eyebrow": "THE ELITE ADDRESS",
                "caption": "96 freehold plots (90–179 sq yd) + 10,000 sq ft clubhouse.",
                "image": "assets/official/club-evening.webp",
                "source_label": "Official Render (Clubhouse)",
                "duration": 4.5,
            },
            {
                "id": "scene_5",
                "eyebrow": "WITHIN YOUR REACH",
                "caption": "HRERA registered · EOI Rs 2L queue / Rs 10L assured till 27 Dec.",
                "image": "assets/official/elite-gate.webp",
                "source_label": "Official Render (Gate)",
                "duration": 4.5,
            },
        ],
    },
    "parents_peace": {
        "label": "Evening Diya → Peaceful Multi-Gen Township",
        "voiceover_script": (
            "Light a quiet evening diya, and imagine a gentler pace of life for your parents and children. "
            "Safe gated avenues, fresh milk booths, organic farming, and fourteen themed gardens for unhurried evening walks. "
            "At The Elite Estate in Sector 91, Sonipat, you don't buy a cramped flat — you own your plot and build a home filled with warmth. "
            "HRERA registered, with Expression of Interest open till twenty-seven December. "
            "Build My Holiday Ghar. We help you own the land."
        ),
        "scenes": [
            {
                "id": "scene_1",
                "eyebrow": "EVENING CALM · FAMILY ROOTS",
                "caption": "Where do your parents walk peacefully without traffic noise?",
                "image": "assets/official/gallery/gal_05.webp",
                "source_label": "Official Gallery (gal_05)",
                "duration": 4.0,
            },
            {
                "id": "scene_2",
                "eyebrow": "GATED CARE · 24/7 CCTV",
                "caption": "A 64-acre township designed for unhurried mornings & warm evenings.",
                "image": "assets/official/elite-gate.webp",
                "source_label": "Official Render (Gate)",
                "duration": 4.5,
            },
            {
                "id": "scene_3",
                "eyebrow": "14 THEMED GARDENS",
                "caption": "Harmony Garden, organic farming & daily milk booths inside the gate.",
                "image": "assets/official/centre-court.webp",
                "source_label": "Official Render (Gardens)",
                "duration": 5.5,
            },
            {
                "id": "scene_4",
                "eyebrow": "THE ELITE ADDRESS · 90–179 SQ YD",
                "caption": "45,000 sq ft of township clubhouses & spaces for every generation.",
                "image": "assets/official/villa-2.webp",
                "source_label": "Official Render (Villa Plot)",
                "duration": 4.5,
            },
            {
                "id": "scene_5",
                "eyebrow": "HRERA REGISTERED TRUST",
                "caption": "EOI open till 27 Dec 2026 (Rs 2L queue / Rs 10L assured).",
                "image": "assets/official/club-evening.webp",
                "source_label": "Official Render (Clubhouse)",
                "duration": 4.5,
            },
        ],
    },
}


def load_config() -> dict[str, Any]:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.exists():
        preset = STORY_PRESETS["delhi_sonipat"]
        cfg = {
            "preset_key": "delhi_sonipat",
            "voice_id": VOICES[0]["id"],
            "music_mood": "warm_acoustic",
            "voiceover_script": preset["voiceover_script"],
            "scenes": preset["scenes"],
            "endcard_title": "Build My Holiday Ghar.\nWe help you own the land.",
            "endcard_cta": "Sector 91, Sonipat · DM 'GARDENS' or visit oneprastha.com",
        }
        save_config(cfg)
        return cfg
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg: dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def apply_preset(preset_key: str) -> dict[str, Any]:
    if preset_key not in STORY_PRESETS:
        raise ValueError(f"Unknown preset: {preset_key}")
    cfg = load_config()
    p = STORY_PRESETS[preset_key]
    cfg["preset_key"] = preset_key
    cfg["voiceover_script"] = p["voiceover_script"]
    cfg["scenes"] = p["scenes"]
    save_config(cfg)
    return cfg


def save_uploaded_scene_image(scene_idx: int, file_bytes: bytes, filename: str) -> dict[str, Any]:
    CUSTOM_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ext = Path(filename).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        ext = ".png"
    fname = f"user_scene_{scene_idx + 1}_{uuid.uuid4().hex[:6]}{ext}"
    out_path = CUSTOM_ASSETS_DIR / fname
    out_path.write_bytes(file_bytes)
    with Image.open(out_path) as im:
        im.verify()

    cfg = load_config()
    rel = f"03_Build_My_Holiday_Ghar_Reel/assets/custom/{fname}"
    cfg["scenes"][scene_idx]["image"] = rel
    cfg["scenes"][scene_idx]["source_label"] = f"Local Upload ({filename})"
    save_config(cfg)
    return cfg


def search_web_images(query: str) -> list[dict[str, str]]:
    """Search clean high-resolution public photos via Openverse & Wikimedia Commons."""
    q = query.strip() or "delhi traffic evening"
    results: list[dict[str, str]] = []
    try:
        r = httpx.get(
            "https://api.openverse.org/v1/images/",
            params={"q": q, "page_size": 9},
            headers={"User-Agent": "OnePrasthaGrowthSuite/1.0"},
            timeout=10,
        )
        if r.status_code == 200:
            for item in r.json().get("results", []):
                url = item.get("url")
                thumb = item.get("thumbnail") or url
                if url and not url.lower().endswith(".svg"):
                    results.append(
                        {
                            "title": (item.get("title") or "Web Photo")[:60],
                            "url": url,
                            "thumb": thumb,
                            "source": "Openverse Web Search",
                        }
                    )
    except Exception:
        pass

    if len(results) < 4:
        try:
            r2 = httpx.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": q,
                    "gsrnamespace": 6,
                    "gsrlimit": 6,
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": 1080,
                    "format": "json",
                },
                headers={"User-Agent": "OnePrasthaGrowthSuite/1.0"},
                timeout=10,
            )
            for p in r2.json().get("query", {}).get("pages", {}).values():
                ii = (p.get("imageinfo") or [{}])[0]
                u = ii.get("thumburl") or ii.get("url")
                mime = ii.get("mime", "")
                if u and ("jpeg" in mime or "png" in mime or "webp" in mime):
                    results.append(
                        {
                            "title": (p.get("title", "Wikimedia") or "").replace("File:", "")[:60],
                            "url": u,
                            "thumb": u,
                            "source": "Wikimedia Commons",
                        }
                    )
        except Exception:
            pass
    return results[:12]


def set_scene_image_from_url_or_asset(scene_idx: int, image_url_or_rel: str, label: str = "") -> dict[str, Any]:
    """Assign either a verified local asset path OR download an external web/Google image URL cleanly."""
    cfg = load_config()
    if not (0 <= scene_idx < len(cfg["scenes"])):
        raise ValueError("Invalid scene index")

    val = image_url_or_rel.strip()
    if val.startswith("http://") or val.startswith("https://"):
        WEB_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        resp = httpx.get(val, follow_redirects=True, headers={"User-Agent": "OnePrasthaGrowthSuite/1.0"}, timeout=15)
        if resp.status_code != 200 or len(resp.content) < 4000:
            raise ValueError(f"Could not download image (HTTP {resp.status_code})")
        fname = f"web_scene_{scene_idx + 1}_{uuid.uuid4().hex[:6]}.jpg"
        out_path = WEB_ASSETS_DIR / fname
        out_path.write_bytes(resp.content)
        with Image.open(out_path) as im:
            im.convert("RGB").save(out_path, format="JPEG", quality=92)
        cfg["scenes"][scene_idx]["image"] = f"03_Build_My_Holiday_Ghar_Reel/assets/web/{fname}"
        cfg["scenes"][scene_idx]["source_label"] = label or "Web / URL Photo"
    else:
        cand = ROOT_DIR / val
        if not cand.exists():
            cand = ROOT_DIR / "assets" / val
            val = f"assets/{val}"
        if not cand.exists():
            raise ValueError(f"Asset not found: {val}")
        cfg["scenes"][scene_idx]["image"] = val
        cfg["scenes"][scene_idx]["source_label"] = label or f"Verified ({cand.name})"

    save_config(cfg)
    return cfg


def generate_script_with_gemini(concept: str, api_key_override: str | None = None) -> dict[str, Any]:
    """Generate fresh 5-scene captions + voiceover script via Gemini 3.5 Flash + Brand Guardrails."""
    cfg = load_config()
    prompt = (
        f"Create a 25-second Instagram Reel script & 5 scene captions for 'Build My Holiday Ghar' by One Prastha "
        f"using this concept: '{concept}'.\n"
        "Requirements:\n"
        "1. First 3s hook in scene 1.\n"
        "2. Feel the escape first, then reveal The Elite Estate (Sector 91 Sonipat, 64 acres, 14 themed gardens, "
        "The Elite Address 96 plots 90-179 sq yd, EOI Rs 2L queue / Rs 10L assured closing 27 Dec 2026, HRERA registered).\n"
        "3. Say 'gardens', NEVER say 'greens'. Never invent prices.\n"
        "4. Voiceover must end with: 'Build My Holiday Ghar. We help you own the land.'\n"
        "Return strict JSON with keys: voiceover_script (string), scenes (array of 5 objects with eyebrow and caption)."
    )
    fallback = {
        "voiceover_script": cfg["voiceover_script"],
        "scenes": [{"eyebrow": s["eyebrow"], "caption": s["caption"]} for s in cfg["scenes"]],
    }
    res = generate_with_gemini(
        system_instruction=build_social_system_prompt(),
        user_prompt=prompt,
        fallback_payload=fallback,
        api_key_override=api_key_override,
        fast_mode=True,
    )
    data = res["data"]
    vo_audit = audit_copy(data.get("voiceover_script", cfg["voiceover_script"]), require_rera_if_mentioned=False)
    cfg["voiceover_script"] = vo_audit["sanitized_text"]
    gen_scenes = data.get("scenes", [])
    for idx, sc in enumerate(cfg["scenes"]):
        if idx < len(gen_scenes):
            eb = audit_copy(gen_scenes[idx].get("eyebrow", sc["eyebrow"]), require_rera_if_mentioned=False)["sanitized_text"]
            cp = audit_copy(gen_scenes[idx].get("caption", sc["caption"]), require_rera_if_mentioned=False)["sanitized_text"]
            sc["eyebrow"] = eb[:42]
            sc["caption"] = cp[:110]
    save_config(cfg)
    return {"config": cfg, "provider": res["provider"], "model": res["model"], "guardrail_passed": vo_audit["passed"]}


def generate_hook_variants(api_key_override: str | None = None) -> dict[str, Any]:
    """Generate 3 distinct 0-3 second Reel hook variants for A/B testing."""
    fallback = {
        "hooks": [
            {
                "angle": "Pain Hook (City Fatigue)",
                "eyebrow": "6:30 PM · DELHI NCR",
                "caption": "Tired of renting someone else's weekend escape?",
                "why_it_works": "Hits Friday-evening traffic frustration of 32-50 NCR professionals in 2 seconds.",
            },
            {
                "angle": "Aspiration Hook (Freedom)",
                "eyebrow": "YOUR OWN LAND · 45 MIN FROM DELHI",
                "caption": "What if your weekend escape belonged to your family forever?",
                "why_it_works": "Shifts mindset from hotel stays to multi-generational land ownership.",
            },
            {
                "angle": "Family & Parents Hook",
                "eyebrow": "14 THEMED GARDENS · SONIPAT",
                "caption": "Where do your parents walk peacefully without traffic noise?",
                "why_it_works": "Triggers warm emotional responsibility for parents & kids.",
            },
        ]
    }
    prompt = (
        "Generate 3 distinct 0-3 second Instagram Reel opening hooks for 'Build My Holiday Ghar' by One Prastha "
        "(The Elite Estate, Sector 91, Sonipat — 14 themed gardens, 96 plots at The Elite Address). "
        "Angles: (1) Pain Hook, (2) Aspiration Hook, (3) Family/Parents Hook. "
        "Rules: Say 'gardens' never 'greens'. Zero invented prices.\n"
        "Return strict JSON: hooks (array of 3 objects with angle, eyebrow, caption, why_it_works)."
    )
    res = generate_with_gemini(
        system_instruction=build_social_system_prompt(),
        user_prompt=prompt,
        fallback_payload=fallback,
        api_key_override=api_key_override,
        fast_mode=True,
    )
    raw_data = res["data"]
    if isinstance(raw_data, list):
        hooks = raw_data[:3]
    elif isinstance(raw_data, dict):
        hooks = raw_data.get("hooks", fallback["hooks"])[:3]
    else:
        hooks = fallback["hooks"]
    for h in hooks:
        h["eyebrow"] = audit_copy(h.get("eyebrow", ""), require_rera_if_mentioned=False)["sanitized_text"]
        h["caption"] = audit_copy(h.get("caption", ""), require_rera_if_mentioned=False)["sanitized_text"]
    return {"hooks": hooks, "provider": res["provider"], "model": res["model"]}


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/georgiab.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


async def _generate_voiceover(text: str, voice_id: str, out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(text, voice=voice_id, rate="-4%")
    await communicate.save(str(out_mp3))


def _probe_audio_duration(audio_path: Path, ffmpeg_exe: str) -> float:
    """Measure exact MP3 duration via ffmpeg stderr info so video never cuts off voiceover."""
    r = subprocess.run([ffmpeg_exe, "-i", str(audio_path)], capture_output=True, text=True)
    import re

    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    if not m:
        return 24.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _generate_ambient_music(out_wav: Path, duration_sec: float, mood: str = "warm_acoustic", sr: int = 44100) -> None:
    n_samples = int(duration_sec * sr)
    t = np.linspace(0, duration_sec, n_samples, endpoint=False)
    signal = np.zeros(n_samples, dtype=np.float64)

    if mood != "none":
        chords = (
            [
                (0.0, duration_sec * 0.25, [261.63, 329.63, 392.00, 493.88, 587.33]),
                (duration_sec * 0.25, duration_sec * 0.52, [220.00, 261.63, 329.63, 392.00, 493.88]),
                (duration_sec * 0.52, duration_sec * 0.78, [174.61, 220.00, 261.63, 329.63, 392.00]),
                (duration_sec * 0.78, duration_sec, [196.00, 246.94, 293.66, 329.63, 392.00]),
            ]
            if mood == "warm_acoustic"
            else [
                (0.0, duration_sec * 0.34, [293.66, 349.23, 440.00, 523.25]),
                (duration_sec * 0.34, duration_sec * 0.67, [246.94, 293.66, 392.00, 493.88]),
                (duration_sec * 0.67, duration_sec, [261.63, 329.63, 392.00, 523.25]),
            ]
        )
        for c_start, c_end, freqs in chords:
            i0 = int(c_start * sr)
            i1 = min(n_samples, int(c_end * sr))
            seg_t = t[i0:i1] - c_start
            dur = max(0.1, c_end - c_start)
            env = np.sin(np.pi * np.clip(seg_t / dur, 0, 1)) ** 0.55
            chord_wave = np.zeros_like(seg_t)
            for idx, f in enumerate(freqs):
                chord_wave += (0.28 / (idx + 1)) * np.sin(2 * math.pi * f * seg_t)
                chord_wave += (0.07 / (idx + 1)) * np.sin(2 * math.pi * (f * 0.5) * seg_t)
            signal[i0:i1] += env * chord_wave

        fade_n = min(n_samples // 4, int(1.2 * sr))
        signal[:fade_n] *= np.linspace(0, 1, fade_n)
        signal[-fade_n:] *= np.linspace(1, 0, fade_n)
        signal = np.clip(signal * 0.22, -0.95, 0.95)

    pcm = (signal * 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _ease_in_out(p: float) -> float:
    return 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, p)))


def _fit_zoom_frame(img: Image.Image, w: int, h: int, zoom: float, pan_x: float = 0.0) -> Image.Image:
    src_w, src_h = img.size
    scale = max(w / src_w, h / src_h) * zoom
    nw, nh = int(src_w * scale), int(src_h * scale)
    resized = img.resize((nw, nh), Image.Resampling.BILINEAR)
    max_x = max(0, nw - w)
    left = int(max_x * min(1.0, max(0.0, 0.5 + pan_x)))
    top = max(0, (nh - h) // 2)
    return resized.crop((left, top, left + w, top + h))


def _draw_wrapped_center(draw: ImageDraw.ImageDraw, text: str, font, cx: int, y_start: int, max_chars: int, fill, line_h: int) -> int:
    y = y_start
    for para in text.split("\n"):
        for line in textwrap.wrap(para, width=max_chars):
            bbox = draw.textbbox((0, 0), line, font=font)
            tw = bbox[2] - bbox[0]
            draw.text((cx - tw // 2, y), line, font=font, fill=fill)
            y += line_h
    return y


def _render_scene_frame(
    scene: dict[str, Any],
    base_img: Image.Image | None,
    prog: float,
    t: float,
    total_dur: float,
    w: int,
    h: int,
    logo_resized: Image.Image | None,
    fonts: tuple,
    scene_idx: int,
) -> Image.Image:
    font_eyebrow, font_caption, font_end_title, font_cta, font_brand_tag = fonts
    eased = _ease_in_out(prog)

    if base_img is None:
        # Luxury Branded End Card
        canvas = Image.new("RGBA", (w, h), (*FOREST, 255))
        draw = ImageDraw.Draw(canvas)
        draw.rectangle([42, 42, w - 42, h - 42], outline=(*GOLD, 220), width=3)
        if logo_resized:
            canvas.paste(logo_resized, ((w - logo_resized.width) // 2, 400), logo_resized)
        eb = "THE ELITE ESTATE BY ONE PRASTHA"
        eb_w = draw.textbbox((0, 0), eb, font=font_eyebrow)[2]
        draw.text(((w - eb_w) // 2, 600), eb, font=font_eyebrow, fill=GOLD)
        draw.rectangle([w // 2 - 90, 662, w // 2 + 90, 667], fill=GOLD)
        y_after = _draw_wrapped_center(draw, scene["caption"], font_end_title, w // 2, 730, 22, WHITE, 86)
        _draw_wrapped_center(draw, scene["cta"], font_cta, w // 2, y_after + 55, 34, IVORY, 48)
        draw.rounded_rectangle([240, 1255, w - 240, 1340], radius=42, fill=GOLD)
        cta_btn = "BOOK GARDEN WALKTHROUGH"
        bw = draw.textbbox((0, 0), cta_btn, font=font_eyebrow)[2]
        draw.text(((w - bw) // 2, 1278), cta_btn, font=font_eyebrow, fill=FOREST)
        return canvas.convert("RGB")

    # Alternating gentle zoom-in / zoom-out + pan
    z0, z1 = (1.0, 1.11) if scene_idx % 2 == 0 else (1.11, 1.0)
    zoom = z0 + (z1 - z0) * eased
    pan_x = (-0.12 + 0.24 * eased) if scene_idx % 2 == 0 else (0.12 - 0.24 * eased)
    bg_img = _fit_zoom_frame(base_img, w, h, zoom, pan_x=pan_x).convert("RGBA")

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.rectangle([0, 0, w, 240], fill=(15, 25, 18, 125))
    odraw.rounded_rectangle([64, 1245, w - 64, 1625], radius=28, fill=(20, 34, 24, 220), outline=(*GOLD, 215), width=2)
    canvas = Image.alpha_composite(bg_img, overlay)
    draw = ImageDraw.Draw(canvas)

    # Top reel progress bar
    draw.rectangle([64, 52, w - 64, 58], fill=(255, 255, 255, 70))
    prog_w = int((w - 128) * min(1.0, t / max(0.1, total_dur)))
    draw.rectangle([64, 52, 64 + prog_w, 58], fill=GOLD)

    if logo_resized:
        small_logo = logo_resized.resize((210, int(logo_resized.height * (210 / logo_resized.width))), Image.Resampling.LANCZOS)
        canvas.paste(small_logo, (64, 88), small_logo)

    eyebrow = scene["eyebrow"].upper()
    eb_w = draw.textbbox((0, 0), eyebrow, font=font_eyebrow)[2]
    draw.text(((w - eb_w) // 2, 1290), eyebrow, font=font_eyebrow, fill=GOLD)
    _draw_wrapped_center(draw, scene["caption"], font_caption, w // 2, 1358, 28, WHITE, 62)

    draw.text((64, 1790), "The Elite Estate by One Prastha · HRERA Registered", font=font_brand_tag, fill=GOLD)
    return canvas.convert("RGB")


def build_reel(config_override: dict[str, Any] | None = None) -> Path:
    """Render cinematic 1080x1920 vertical Instagram Reel MP4 with crossfades, voiceover & music."""
    cfg = load_config()
    if config_override:
        cfg.update(config_override)
        save_config(cfg)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    voice_mp3 = OUT_DIR / "voiceover.mp3"
    music_wav = OUT_DIR / "ambient_music.wav"
    silent_mp4 = OUT_DIR / "reel_video_only.mp4"
    final_mp4 = OUT_DIR / "build_my_holiday_ghar_reel.mp4"

    # 1. Neural Voiceover & probe exact duration
    asyncio.run(_generate_voiceover(cfg["voiceover_script"], cfg.get("voice_id", VOICES[0]["id"]), voice_mp3))
    vo_dur = _probe_audio_duration(voice_mp3, ffmpeg_exe)
    endcard_dur = 4.5
    scenes_total = max(18.5, vo_dur - 1.2)
    total_dur = min(30.0, max(22.0, scenes_total + endcard_dur))

    # Distribute scene durations proportionally
    raw_scenes = cfg["scenes"]
    raw_sum = sum(float(s.get("duration", 4.5)) for s in raw_scenes) or 22.0
    timeline: list[dict[str, Any]] = []
    cursor = 0.0
    for idx, sc in enumerate(raw_scenes):
        dur = (float(sc.get("duration", 4.5)) / raw_sum) * (total_dur - endcard_dur)
        timeline.append({**sc, "idx": idx, "start": cursor, "end": cursor + dur, "is_endcard": False})
        cursor += dur
    timeline.append(
        {
            "id": "endcard",
            "idx": len(raw_scenes),
            "start": cursor,
            "end": total_dur,
            "is_endcard": True,
            "caption": cfg.get("endcard_title", "Build My Holiday Ghar.\nWe help you own the land."),
            "cta": cfg.get("endcard_cta", "Sector 91, Sonipat · DM 'GARDENS' or visit oneprastha.com"),
        }
    )

    # 2. Synthesize matched ambient music bed
    _generate_ambient_music(music_wav, duration_sec=total_dur, mood=cfg.get("music_mood", "warm_acoustic"))

    # 3. Preload & color-balance scene images
    loaded_imgs: dict[str, Image.Image | None] = {"endcard": None}
    for sc in timeline:
        if sc["is_endcard"]:
            continue
        p = ROOT_DIR / sc["image"]
        if not p.exists():
            p = OFFICIAL_DIR / "elite-gate.webp"
        im = Image.open(p).convert("RGB")
        loaded_imgs[sc["id"]] = ImageEnhance.Brightness(im).enhance(0.76)

    logo_path = OFFICIAL_DIR / "logo-white.png"
    logo_img = Image.open(logo_path).convert("RGBA") if logo_path.exists() else None
    logo_resized = logo_img.resize((300, int(logo_img.height * (300 / logo_img.width))), Image.Resampling.LANCZOS) if logo_img else None

    fonts = (
        _load_font(29, bold=True),
        _load_font(47, bold=True),
        _load_font(66, bold=True),
        _load_font(32, bold=False),
        _load_font(25, bold=False),
    )

    w, h, fps = 1080, 1920, 24
    total_frames = int(total_dur * fps)
    xfade_sec = 0.45

    proc = subprocess.Popen(
        [
            ffmpeg_exe, "-y", "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{w}x{h}", "-pix_fmt", "rgb24", "-r", str(fps), "-i", "-",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "20",
            str(silent_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None

    for f_idx in range(total_frames):
        t = f_idx / fps
        cur_i = next((i for i, s in enumerate(timeline) if s["start"] <= t < s["end"]), len(timeline) - 1)
        sc = timeline[cur_i]
        prog = (t - sc["start"]) / max(0.01, sc["end"] - sc["start"])
        frame = _render_scene_frame(sc, loaded_imgs[sc["id"]], prog, t, total_dur, w, h, logo_resized, fonts, cur_i)

        # Smooth cross-dissolve into next scene during last 0.45s
        time_left = sc["end"] - t
        if cur_i < len(timeline) - 1 and time_left < xfade_sec:
            next_sc = timeline[cur_i + 1]
            alpha = 1.0 - (time_left / xfade_sec)
            next_frame = _render_scene_frame(next_sc, loaded_imgs[next_sc["id"]], 0.0, t, total_dur, w, h, logo_resized, fonts, cur_i + 1)
            frame = Image.blend(frame, next_frame, alpha)

        if t < 0.4:
            frame = ImageEnhance.Brightness(frame).enhance(t / 0.4)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg video encode failed: {proc.returncode}")

    cmd_mix = [
        ffmpeg_exe, "-y",
        "-i", str(silent_mp4),
        "-i", str(voice_mp3),
        "-i", str(music_wav),
        "-filter_complex",
        "[1:a]volume=1.25[vo];[2:a]volume=0.28[bg];[vo][bg]amix=inputs=2:duration=longest:dropout_transition=2[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(final_mp4),
    ]
    res = subprocess.run(cmd_mix, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed: {res.stderr[-400:]}")
    if silent_mp4.exists():
        silent_mp4.unlink(missing_ok=True)
    return final_mp4


if __name__ == "__main__":
    out = build_reel()
    print(f"Cinema Reel built: {out} ({out.stat().st_size} bytes)")
