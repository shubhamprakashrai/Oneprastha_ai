"""Task 3: Build 'Build My Holiday Ghar' 1080x1920 Vertical Instagram Reel (.mp4)."""

from __future__ import annotations

import asyncio
import math
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
REEL_DIR = Path(__file__).resolve().parent
ASSETS_DIR = REEL_DIR / "assets"
OUT_DIR = REEL_DIR / "outputs"
OFFICIAL_DIR = ROOT_DIR / "assets" / "official"

FOREST = (31, 51, 36)
GOLD = (215, 173, 108)
IVORY = (248, 246, 240)
WHITE = (255, 255, 255)

REEL_SCENES: list[dict[str, Any]] = [
    {
        "id": "hook",
        "start": 0.0,
        "end": 3.5,
        "image": str(ASSETS_DIR / "scene1_delhi_traffic.jpg"),
        "fallback": str(OFFICIAL_DIR / "aerial.webp"),
        "eyebrow": "6:30 PM · DELHI NCR",
        "caption": "Tired of renting someone else's weekend escape?",
        "zoom_from": 1.0,
        "zoom_to": 1.09,
        "darkness": 0.65,
    },
    {
        "id": "escape",
        "start": 3.5,
        "end": 8.0,
        "image": str(ASSETS_DIR / "scene2_balcony_calm.jpg"),
        "fallback": str(OFFICIAL_DIR / "centre-court.webp"),
        "eyebrow": "CLOSE YOUR EYES TO THE RUSH",
        "caption": "Imagine waking up in silence — on land that is truly yours.",
        "zoom_from": 1.08,
        "zoom_to": 1.0,
        "darkness": 0.78,
    },
    {
        "id": "gardens",
        "start": 8.0,
        "end": 13.5,
        "image": str(OFFICIAL_DIR / "centre-court.webp"),
        "fallback": str(OFFICIAL_DIR / "centre-court.webp"),
        "eyebrow": "SECTOR 91, SONIPAT · 64 ACRES",
        "caption": "Welcome to The Elite Estate — 14 themed gardens & Harmony Garden.",
        "zoom_from": 1.0,
        "zoom_to": 1.10,
        "darkness": 0.80,
    },
    {
        "id": "plots",
        "start": 13.5,
        "end": 19.0,
        "image": str(OFFICIAL_DIR / "villa-2.webp"),
        "fallback": str(OFFICIAL_DIR / "villa-2.webp"),
        "eyebrow": "THE ELITE ADDRESS · 96 PLOTS",
        "caption": "Own a 90 to 179 sq yd plot — build your holiday ghar at your pace.",
        "zoom_from": 1.08,
        "zoom_to": 1.0,
        "darkness": 0.78,
    },
    {
        "id": "reach",
        "start": 19.0,
        "end": 23.0,
        "image": str(OFFICIAL_DIR / "club-evening.webp"),
        "fallback": str(OFFICIAL_DIR / "elite-gate.webp"),
        "eyebrow": "WITHIN REACH · HRERA REGISTERED",
        "caption": "10,000 sq ft clubhouse · EOI till 27 Dec 2026 (Rs 2L queue / Rs 10L assured).",
        "zoom_from": 1.0,
        "zoom_to": 1.08,
        "darkness": 0.76,
    },
    {
        "id": "endcard",
        "start": 23.0,
        "end": 27.5,
        "image": "__ENDCARD__",
        "fallback": str(OFFICIAL_DIR / "elite-gate.webp"),
        "eyebrow": "THE ELITE ESTATE BY ONE PRASTHA",
        "caption": "Build My Holiday Ghar.\nWe help you own the land.",
        "cta": "Sector 91, Sonipat · DM 'GARDENS' or visit oneprastha.com",
        "zoom_from": 1.0,
        "zoom_to": 1.0,
        "darkness": 1.0,
    },
]

VOICEOVER_SCRIPT = (
    "Tired of renting someone else's weekend escape? "
    "Close your eyes to Delhi's traffic and rush. "
    "Now imagine waking up to quiet mornings, surrounded by fourteen themed gardens at The Elite Estate in Sector 91, Sonipat. "
    "Ninety-six exclusive plots at The Elite Address, your own clubhouse, organic farming, and HRERA verified peace of mind — "
    "with Expression of Interest open till twenty-seven December. "
    "Build My Holiday Ghar. We help you own the land."
)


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


async def _generate_voiceover(out_mp3: Path) -> None:
    communicate = edge_tts.Communicate(VOICEOVER_SCRIPT, voice="en-IN-NeerjaNeural", rate="-4%")
    await communicate.save(str(out_mp3))


def _generate_ambient_music(out_wav: Path, duration_sec: float = 27.5, sr: int = 44100) -> None:
    """Synthesize a warm, emotional acoustic ambient chord progression (Cmaj9 -> Am9 -> Fmaj9 -> G6)."""
    n_samples = int(duration_sec * sr)
    t = np.linspace(0, duration_sec, n_samples, endpoint=False)
    signal = np.zeros(n_samples, dtype=np.float64)

    chords = [
        (0.0, 7.0, [261.63, 329.63, 392.00, 493.88, 587.33]),   # Cmaj9
        (7.0, 14.0, [220.00, 261.63, 329.63, 392.00, 493.88]),  # Am9
        (14.0, 21.0, [174.61, 220.00, 261.63, 329.63, 392.00]), # Fmaj9
        (21.0, 27.5, [196.00, 246.94, 293.66, 329.63, 392.00]), # G6
    ]
    for c_start, c_end, freqs in chords:
        i0 = int(c_start * sr)
        i1 = min(n_samples, int(c_end * sr))
        seg_t = t[i0:i1] - c_start
        dur = c_end - c_start
        env = np.sin(np.pi * np.clip(seg_t / dur, 0, 1)) ** 0.55
        chord_wave = np.zeros_like(seg_t)
        for idx, f in enumerate(freqs):
            # Subtle warmth harmonics + gentle shimmer
            chord_wave += (0.28 / (idx + 1)) * np.sin(2 * math.pi * f * seg_t)
            chord_wave += (0.08 / (idx + 1)) * np.sin(2 * math.pi * (f * 0.5) * seg_t)
        signal[i0:i1] += env * chord_wave

    # Gentle fade in/out
    fade_n = int(1.2 * sr)
    signal[:fade_n] *= np.linspace(0, 1, fade_n)
    signal[-fade_n:] *= np.linspace(1, 0, fade_n)
    signal = np.clip(signal * 0.22, -0.95, 0.95)
    pcm = (signal * 32767).astype(np.int16)

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _fit_zoom_frame(img: Image.Image, w: int, h: int, zoom: float) -> Image.Image:
    src_w, src_h = img.size
    scale = max(w / src_w, h / src_h) * zoom
    nw, nh = int(src_w * scale), int(src_h * scale)
    resized = img.resize((nw, nh), Image.Resampling.BILINEAR)
    left = max(0, (nw - w) // 2)
    top = max(0, (nh - h) // 2)
    return resized.crop((left, top, left + w, top + h))


def _draw_wrapped_center(draw: ImageDraw.ImageDraw, text: str, font, cx: int, y_start: int, max_chars: int, fill, line_h: int) -> int:
    import textwrap

    y = y_start
    for para in text.split("\n"):
        for line in textwrap.wrap(para, width=max_chars):
            bbox = draw.textbbox((0, 0), line, font=font)
            tw = bbox[2] - bbox[0]
            draw.text((cx - tw // 2, y), line, font=font, fill=fill)
            y += line_h
    return y


def build_reel() -> Path:
    """Render the 27.5s 1080x1920 vertical Instagram Reel MP4 with audio + captions."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    voice_mp3 = OUT_DIR / "voiceover.mp3"
    music_wav = OUT_DIR / "ambient_music.wav"
    silent_mp4 = OUT_DIR / "reel_video_only.mp4"
    final_mp4 = OUT_DIR / "build_my_holiday_ghar_reel.mp4"

    # 1. Generate Neural AI Voiceover & Ambient Music
    asyncio.run(_generate_voiceover(voice_mp3))
    _generate_ambient_music(music_wav, duration_sec=27.5)

    # 2. Preload visual sources
    w, h, fps = 1080, 1920, 24
    total_dur = 27.5
    total_frames = int(total_dur * fps)

    loaded_imgs: dict[str, Image.Image] = {}
    for sc in REEL_SCENES:
        if sc["image"] == "__ENDCARD__":
            continue
        p = Path(sc["image"])
        if not p.exists():
            p = Path(sc["fallback"])
        im = Image.open(p).convert("RGB")
        loaded_imgs[sc["id"]] = ImageEnhance.Brightness(im).enhance(sc["darkness"])

    logo_path = OFFICIAL_DIR / "logo-white.png"
    logo_img = Image.open(logo_path).convert("RGBA") if logo_path.exists() else None
    if logo_img:
        lw = 300
        lh = int(logo_img.height * (lw / logo_img.width))
        logo_resized = logo_img.resize((lw, lh), Image.Resampling.LANCZOS)
    else:
        logo_resized = None

    font_eyebrow = _load_font(30, bold=True)
    font_caption = _load_font(48, bold=True)
    font_end_title = _load_font(66, bold=True)
    font_cta = _load_font(32, bold=False)
    font_brand_tag = _load_font(26, bold=False)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd_video = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{w}x{h}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "20",
        str(silent_mp4),
    ]
    proc = subprocess.Popen(cmd_video, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    for f_idx in range(total_frames):
        t = f_idx / fps
        scene = next((s for s in REEL_SCENES if s["start"] <= t < s["end"]), REEL_SCENES[-1])
        prog = (t - scene["start"]) / max(0.01, scene["end"] - scene["start"])

        if scene["image"] == "__ENDCARD__":
            canvas = Image.new("RGBA", (w, h), (*FOREST, 255))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([42, 42, w - 42, h - 42], outline=(*GOLD, 210), width=3)
            if logo_resized:
                canvas.paste(logo_resized, ((w - logo_resized.width) // 2, 420), logo_resized)
            draw.text((w // 2 - 260, 620), scene["eyebrow"], font=font_eyebrow, fill=GOLD)
            draw.rectangle([w // 2 - 90, 680, w // 2 + 90, 685], fill=GOLD)
            y_after = _draw_wrapped_center(draw, scene["caption"], font_end_title, w // 2, 750, 22, WHITE, 86)
            _draw_wrapped_center(draw, scene["cta"], font_cta, w // 2, y_after + 60, 34, IVORY, 48)
            draw.rounded_rectangle([240, 1260, w - 240, 1345], radius=42, fill=GOLD)
            draw.text((318, 1284), "BOOK GARDEN WALKTHROUGH", font=font_eyebrow, fill=FOREST)
            frame_rgb = canvas.convert("RGB")
        else:
            zoom = scene["zoom_from"] + (scene["zoom_to"] - scene["zoom_from"]) * prog
            bg_img = _fit_zoom_frame(loaded_imgs[scene["id"]], w, h, zoom).convert("RGBA")

            # Bottom gradient scrim + subtle top vignette for Instagram UI safe zones
            overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            odraw = ImageDraw.Draw(overlay)
            odraw.rectangle([0, 0, w, 240], fill=(15, 25, 18, 115))
            odraw.rounded_rectangle([68, 1260, w - 68, 1620], radius=28, fill=(20, 34, 24, 215), outline=(*GOLD, 210), width=2)
            canvas = Image.alpha_composite(bg_img, overlay)
            draw = ImageDraw.Draw(canvas)

            if logo_resized:
                small_logo = logo_resized.resize((210, int(logo_resized.height * (210 / logo_resized.width))), Image.Resampling.LANCZOS)
                canvas.paste(small_logo, (64, 96), small_logo)

            # Hook / Scene Eyebrow & Burned-In Caption
            eyebrow = scene["eyebrow"]
            eb_bbox = draw.textbbox((0, 0), eyebrow, font=font_eyebrow)
            draw.text(((w - (eb_bbox[2] - eb_bbox[0])) // 2, 1300), eyebrow, font=font_eyebrow, fill=GOLD)
            _draw_wrapped_center(draw, scene["caption"], font_caption, w // 2, 1365, 28, WHITE, 62)

            # Subtle watermark tag at bottom safe zone
            draw.text((68, 1785), "The Elite Estate by One Prastha · HRERA Registered", font=font_brand_tag, fill=(215, 173, 108))
            frame_rgb = canvas.convert("RGB")

        # Gentle fade-in on first 0.5s
        if t < 0.5:
            frame_rgb = ImageEnhance.Brightness(frame_rgb).enhance(t / 0.5)

        proc.stdin.write(frame_rgb.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg video encode failed with exit code {proc.returncode}")

    # 3. Mix AI Voiceover (loud & clear) + Ambient Music (soft -15dB bed) onto video
    cmd_mix = [
        ffmpeg_exe,
        "-y",
        "-i", str(silent_mp4),
        "-i", str(voice_mp3),
        "-i", str(music_wav),
        "-filter_complex",
        "[1:a]volume=1.25[vo];[2:a]volume=0.30[bg];[vo][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(final_mp4),
    ]
    res = subprocess.run(cmd_mix, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed: {res.stderr[-400:]}")

    return final_mp4


if __name__ == "__main__":
    out = build_reel()
    print(f"Reel built successfully: {out} ({out.stat().st_size} bytes)")
