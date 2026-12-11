"""Multi-tier dynamic image provider with 20+ verified One Prastha gallery/render visuals and local upload."""

from __future__ import annotations

import os
import random
import uuid
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from PIL import Image, ImageEnhance, ImageFilter

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

ASSETS_DIR = ROOT_DIR / "assets"
OFFICIAL_DIR = ASSETS_DIR / "official"
GALLERY_DIR = OFFICIAL_DIR / "gallery"
CUSTOM_DIR = ASSETS_DIR / "custom"
AI_IMG_DIR = ASSETS_DIR / "ai_generated"

BASE_OFFICIAL_POOL = [
    "official/elite-gate.webp",
    "official/centre-court.webp",
    "official/villa-2.webp",
    "official/club-evening.webp",
    "official/aerial.webp",
]

LAYOUT_STYLES = ["editorial_bottom", "framed_gold_card", "twilight_split"]


def list_verified_official_pool() -> list[str]:
    """Return all verified One Prastha renders and gallery photos."""
    pool: list[str] = []
    for rel in BASE_OFFICIAL_POOL:
        if (ASSETS_DIR / rel).exists():
            pool.append(rel)
    if GALLERY_DIR.exists():
        for p in sorted(GALLERY_DIR.iterdir()):
            if p.suffix.lower() in {".webp", ".jpg", ".jpeg", ".png"}:
                pool.append(f"official/gallery/{p.name}")
    return pool or BASE_OFFICIAL_POOL


def _try_gemini_image(prompt: str, api_key: str) -> bytes | None:
    if not api_key:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=prompt,
        )
        for cand in resp.candidates or []:
            for part in cand.content.parts or []:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    return inline.data
    except Exception:
        return None
    return None


def _try_hf_image(prompt: str, hf_token: str) -> bytes | None:
    if not hf_token:
        return None
    try:
        url = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
        resp = httpx.post(
            url,
            headers={"Authorization": f"Bearer {hf_token}"},
            json={"inputs": prompt},
            timeout=25,
        )
        if resp.status_code == 200 and "image" in (resp.headers.get("content-type") or ""):
            return resp.content
    except Exception:
        return None
    return None


def _synthesize_variant(official_rel: str, seed_tag: str) -> Path:
    """Create a noticeably fresh crop & luxury grade variant from a verified One Prastha asset."""
    AI_IMG_DIR.mkdir(parents=True, exist_ok=True)
    src_path = ASSETS_DIR / official_rel
    if not src_path.exists():
        src_path = OFFICIAL_DIR / "elite-gate.webp"

    with Image.open(src_path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        crop_pct = random.uniform(0.76, 0.92)
        cw, ch = int(w * crop_pct), int(h * crop_pct)
        x0 = random.randint(0, max(0, w - cw))
        y0 = random.randint(0, max(0, h - ch))
        cropped = rgb.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.Resampling.LANCZOS)
        cropped = ImageEnhance.Contrast(cropped).enhance(random.uniform(1.04, 1.14))
        cropped = ImageEnhance.Color(cropped).enhance(random.uniform(1.05, 1.18))
        cropped = cropped.filter(ImageFilter.SHARPEN)

        out_name = f"dyn_{seed_tag}_{uuid.uuid4().hex[:6]}.png"
        out_path = AI_IMG_DIR / out_name
        cropped.save(out_path, format="PNG")
        return out_path


def pick_distinct_batch(count: int, exclude_rels: list[str] | None = None) -> list[str]:
    """Pick `count` distinct images from the 20+ verified One Prastha pool, avoiding recent slides."""
    pool = list_verified_official_pool()
    excluded = set(exclude_rels or [])
    fresh = [p for p in pool if p not in excluded]
    if len(fresh) < count:
        fresh = pool[:]
    random.shuffle(fresh)
    chosen = [fresh[i % len(fresh)] for i in range(count)]
    return chosen


def resolve_slide_background(
    slide: dict[str, Any],
    slide_index: int,
    mode: str = "auto",
    api_key_override: str | None = None,
    preferred_official_rel: str | None = None,
) -> dict[str, Any]:
    """Resolve background image path for a slide."""
    pool = list_verified_official_pool()
    chosen_official = preferred_official_rel or pool[slide_index % len(pool)]

    if mode == "official":
        return {
            "image_rel": chosen_official,
            "source": f"official ({Path(chosen_official).name})",
        }

    visual_prompt = (
        f"Luxury North Indian residential plotted township, {slide.get('headline', '')}, "
        f"{slide.get('subtext', '')}, lush landscaped gardens, warm golden hour sunlight, no text"
    )
    g_key = (api_key_override or os.getenv("GEMINI_API_KEY", "")).strip()
    hf_key = os.getenv("HF_API_TOKEN", "").strip()

    raw_bytes = _try_gemini_image(visual_prompt, g_key)
    provider = "gemini_image"
    if not raw_bytes:
        raw_bytes = _try_hf_image(visual_prompt, hf_key)
        provider = "hf_flux"

    if raw_bytes:
        AI_IMG_DIR.mkdir(parents=True, exist_ok=True)
        fname = f"ai_slide_{slide_index + 1}_{uuid.uuid4().hex[:6]}.png"
        (AI_IMG_DIR / fname).write_bytes(raw_bytes)
        return {
            "image_rel": f"ai_generated/{fname}",
            "source": provider,
        }

    variant_path = _synthesize_variant(chosen_official, f"s{slide_index + 1}")
    return {
        "image_rel": f"ai_generated/{variant_path.name}",
        "source": f"dynamic_pool ({Path(chosen_official).name})",
    }


def save_uploaded_slide_image(file_bytes: bytes, original_filename: str, slide_no: int) -> str:
    """Validate and save user-uploaded image under assets/custom/ and return relative asset path."""
    CUSTOM_DIR.mkdir(parents=True, exist_ok=True)
    ext = Path(original_filename).suffix.lower()
    if ext not in {".png", ".jpg", ".jpeg", ".webp"}:
        ext = ".png"
    fname = f"custom_slide_{slide_no}_{uuid.uuid4().hex[:6]}{ext}"
    out_path = CUSTOM_DIR / fname
    out_path.write_bytes(file_bytes)
    with Image.open(out_path) as im:
        im.verify()
    return f"custom/{fname}"
