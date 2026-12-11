"""Generates high-resolution 1080x1350 Instagram Carousel PNG slides across dynamic luxury layouts."""

from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
OFFICIAL_DIR = ASSETS_DIR / "official"
CAROUSEL_OUT = ROOT_DIR / "01_Social_Media_AI_Agent" / "outputs" / "carousel"

FOREST = (31, 51, 36)       # #1f3324
GOLD = (215, 173, 108)      # #d7ad6c
BRONZE = (166, 124, 77)     # #a67c4d
IVORY = (248, 246, 240)     # #f8f6f0
WHITE = (255, 255, 255)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/georgiab.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/georgia.ttf",
            "C:/Windows/Fonts/calibri.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fit_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w, new_h = int(src_w * scale), int(src_h * scale)
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _resolve_bg(img_name: str) -> Path:
    for cand in [ASSETS_DIR / img_name, OFFICIAL_DIR / img_name, OFFICIAL_DIR / "elite-gate.webp"]:
        if cand.exists() and cand.is_file():
            return cand
    return OFFICIAL_DIR / "elite-gate.webp"


def render_carousel_slides(slides: list[dict[str, Any]], layout_style: str = "editorial_bottom") -> list[str]:
    """Render 1080x1350 PNG slides in one of 3 dynamic luxury layouts."""
    CAROUSEL_OUT.mkdir(parents=True, exist_ok=True)
    w, h = 1080, 1350

    font_eyebrow = _load_font(25, bold=True)
    font_title = _load_font(56, bold=True)
    font_body = _load_font(32, bold=False)
    font_footer = _load_font(22, bold=False)

    logo_path = OFFICIAL_DIR / "logo-white.png"
    logo_img = Image.open(logo_path).convert("RGBA") if logo_path.exists() else None

    generated_files: list[str] = []
    for idx, slide in enumerate(slides, start=1):
        bg_path = _resolve_bg(slide.get("image", "official/elite-gate.webp"))
        bg = Image.open(bg_path).convert("RGB")

        if layout_style == "framed_gold_card":
            # Rich Forest Canvas with top architectural window + bottom ivory-gold editorial panel
            canvas = Image.new("RGBA", (w, h), (*FOREST, 255))
            photo = _fit_cover(bg, w - 96, 730)
            photo = ImageEnhance.Brightness(photo).enhance(0.92)
            canvas.paste(photo, (48, 135))
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([48, 135, w - 48, 865], outline=GOLD, width=3)
            draw.rectangle([24, 24, w - 24, h - 24], outline=(*GOLD, 120), width=2)

            if logo_img:
                lw = 210
                lh = int(logo_img.height * (lw / logo_img.width))
                canvas.paste(logo_img.resize((lw, lh), Image.Resampling.LANCZOS), (52, 48), logo_img.resize((lw, lh), Image.Resampling.LANCZOS))

            draw.rounded_rectangle([w - 168, 52, w - 52, 98], radius=22, fill=(20, 34, 24), outline=GOLD, width=2)
            draw.text((w - 135, 63), f"{idx} / {len(slides)}", font=font_eyebrow, fill=GOLD)

            y_cursor = 900
            draw.text((54, y_cursor), slide.get("eyebrow", "THE ELITE ESTATE").upper(), font=font_eyebrow, fill=GOLD)
            y_cursor += 44
            for line in textwrap.wrap(slide.get("headline", ""), width=28)[:3]:
                draw.text((54, y_cursor), line, font=font_title, fill=WHITE)
                y_cursor += 68
            y_cursor += 14
            for line in textwrap.wrap(slide.get("subtext", ""), width=50)[:3]:
                draw.text((54, y_cursor), line, font=font_body, fill=IVORY)
                y_cursor += 42
            draw.text((54, h - 66), "One Prastha · Sector 91, Sonipat · HRERA Registered", font=font_footer, fill=GOLD)

        elif layout_style == "twilight_split":
            # Full-bleed image with floating dark forest glass card in center-bottom
            photo = ImageEnhance.Brightness(_fit_cover(bg, w, h)).enhance(0.80)
            canvas = photo.convert("RGBA")
            overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            odraw = ImageDraw.Draw(overlay)
            odraw.rounded_rectangle([54, 740, w - 54, h - 90], radius=28, fill=(22, 36, 26, 224), outline=(*GOLD, 210), width=2)
            canvas = Image.alpha_composite(canvas, overlay)
            draw = ImageDraw.Draw(canvas)

            if logo_img:
                lw = 225
                lh = int(logo_img.height * (lw / logo_img.width))
                l_res = logo_img.resize((lw, lh), Image.Resampling.LANCZOS)
                canvas.paste(l_res, (62, 56), l_res)

            draw.rounded_rectangle([w - 172, 60, w - 62, 108], radius=24, fill=(22, 36, 26, 220), outline=GOLD, width=2)
            draw.text((w - 138, 72), f"{idx} / {len(slides)}", font=font_eyebrow, fill=GOLD)

            y_cursor = 785
            draw.text((92, y_cursor), slide.get("eyebrow", "THE ELITE ESTATE").upper(), font=font_eyebrow, fill=GOLD)
            y_cursor += 44
            for line in textwrap.wrap(slide.get("headline", ""), width=25)[:3]:
                draw.text((92, y_cursor), line, font=font_title, fill=WHITE)
                y_cursor += 68
            y_cursor += 14
            for line in textwrap.wrap(slide.get("subtext", ""), width=44)[:4]:
                draw.text((92, y_cursor), line, font=font_body, fill=IVORY)
                y_cursor += 42
            draw.text((92, h - 132), "The Elite Estate by One Prastha · Sector 91, Sonipat", font=font_footer, fill=GOLD)

        else:
            # Classic editorial_bottom full bleed
            photo = ImageEnhance.Brightness(_fit_cover(bg, w, h)).enhance(0.74)
            canvas = photo.convert("RGBA")
            overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            odraw = ImageDraw.Draw(overlay)
            for y in range(0, 260):
                odraw.line([(0, y), (w, y)], fill=(18, 30, 21, int(170 * (1 - y / 260))))
            for y in range(560, h):
                ratio = (y - 560) / (h - 560)
                odraw.line([(0, y), (w, y)], fill=(20, 34, 24, int(235 * (ratio ** 0.75))))
            canvas = Image.alpha_composite(canvas, overlay)
            draw = ImageDraw.Draw(canvas)
            draw.rectangle([28, 28, w - 28, h - 28], outline=(*GOLD, 160), width=2)

            if logo_img:
                lw = 230
                lh = int(logo_img.height * (lw / logo_img.width))
                l_res = logo_img.resize((lw, lh), Image.Resampling.LANCZOS)
                canvas.paste(l_res, (64, 58), l_res)

            draw.rounded_rectangle([w - 172, 62, w - 64, 110], radius=24, fill=(31, 51, 36, 210), outline=(*GOLD, 220), width=2)
            draw.text((w - 140, 73), f"{idx} / {len(slides)}", font=font_eyebrow, fill=GOLD)

            y_cursor = 810
            draw.text((70, y_cursor), slide.get("eyebrow", "THE ELITE ESTATE").upper(), font=font_eyebrow, fill=GOLD)
            y_cursor += 46
            draw.rectangle([70, y_cursor, 156, y_cursor + 4], fill=GOLD)
            y_cursor += 28
            for line in textwrap.wrap(slide.get("headline", ""), width=26)[:3]:
                draw.text((70, y_cursor), line, font=font_title, fill=WHITE)
                y_cursor += 72
            y_cursor += 16
            for line in textwrap.wrap(slide.get("subtext", ""), width=46)[:4]:
                draw.text((70, y_cursor), line, font=font_body, fill=IVORY)
                y_cursor += 44
            draw.text((70, h - 78), "The Elite Estate by One Prastha · Sector 91, Sonipat · HRERA Registered", font=font_footer, fill=GOLD)

        out_name = f"slide_{idx}.png"
        canvas.convert("RGB").save(CAROUSEL_OUT / out_name, format="PNG", optimize=True)
        generated_files.append(out_name)

    return generated_files
