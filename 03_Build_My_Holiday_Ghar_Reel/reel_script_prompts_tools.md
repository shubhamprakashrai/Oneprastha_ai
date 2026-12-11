# Task 3: "Build My Holiday Ghar" — Script, Prompts & Tools Used

**Project:** The Elite Estate by One Prastha (Sector 91, Sonipat, Haryana)  
**Concept:** *Build My Holiday Ghar* — owning the land for your family's weekend/holiday sanctuary, not buying a cookie-cutter built house.  
**Format:** 27.5-second Vertical Instagram Reel (`1080x1920`, 9:16, 24fps, H.264 + AAC)

---

## 1. Timestamped Script & Storyboard

| Time | Beat | Visual | Burned-In Caption | Voiceover (Hinglish/English) |
| :--- | :--- | :--- | :--- | :--- |
| **0.0–3.5s** | **3-Sec Hook** | Delhi evening traffic blur (`scene1_delhi_traffic.png`, AI-generated) | *Tired of renting someone else's weekend escape?* | "Tired of renting someone else's weekend escape?" |
| **3.5–8.0s** | **The Escape** | Quiet sunlit terrace morning with coffee (`scene2_balcony_calm.png`, AI-generated) | *Imagine waking up in silence — on land that is truly yours.* | "Close your eyes to Delhi's traffic and rush." |
| **8.0–13.5s** | **The Reveal** | Official `oneprastha.com` Centre Court / Harmony Garden render | *Welcome to The Elite Estate — 14 themed gardens & Harmony Garden.* | "Now imagine waking up to quiet mornings, surrounded by fourteen themed gardens at The Elite Estate in Sector 91, Sonipat." |
| **13.5–19.0s** | **Own the Land** | Official Villa Plot render (`villa-2.webp`) | *Own a 90 to 179 sq yd plot — build your holiday ghar at your pace.* | "Ninety-six exclusive plots at The Elite Address, your own clubhouse, organic farming, and HRERA verified peace of mind—" |
| **19.0–23.0s** | **Within Reach** | Official Evening Clubhouse render (`club-evening.webp`) | *10,000 sq ft clubhouse · EOI till 27 Dec 2026 (Rs 2L queue / Rs 10L assured).* | "—with Expression of Interest open till twenty-seven December." |
| **23.0–27.5s** | **Mandatory End Card** | One Prastha Forest Green + Gold branded frame + Logo | **Build My Holiday Ghar. We help you own the land.** + CTA | "Build My Holiday Ghar. We help you own the land." |

---

## 2. Exact Prompts Used

### Image Prompt 1 (Opening Hook — Delhi Traffic Hustle)
> "Vertical 9:16 photorealistic cinematic image for an Instagram Reel opening scene: Delhi evening bumper-to-bumper traffic blur with warm red taillights, city flyover haze, and hustle in moody twilight tones. Clean photography, no text, no logos, no watermarks."

### Image Prompt 2 (Emotional Transition — Calm Morning)
> "Vertical 9:16 photorealistic cinematic image for an Instagram Reel transition scene: A calm Indian family member standing on a sunlit terrace/balcony holding a warm ceramic coffee cup, eyes softly closed, transitioning from city stress into peaceful golden morning light and lush landscaped gardens ahead. Warm luxury aesthetic, no text, no logos, no watermarks."

### Voiceover Script Prompt (Brand-Grounded via Gemini)
> "Write a 25-second emotional yet grounded Reel voiceover for Delhi NCR families (age 32-50) for 'Build My Holiday Ghar' at The Elite Estate by One Prastha (Sector 91, Sonipat). Contrast city hustle with 14 themed gardens (never say 'greens'), 96 plots at The Elite Address, HRERA peace of mind, and EOI closing 27 Dec 2026. End with exact line: 'Build My Holiday Ghar. We help you own the land.'"

---

## 3. Tools & Pipeline Connected
1. **Visuals:** Nano Banana AI Image Generator (2 opening 9:16 lifestyle frames) + Verified `oneprastha.com` architectural renders (`centre-court.webp`, `villa-2.webp`, `club-evening.webp`, `logo-white.png`).
2. **AI Voiceover:** Microsoft Neural TTS (`edge-tts`, voice `en-IN-NeerjaNeural`) for warm Indian-English delivery.
3. **Music Bed:** Programmatic warm acoustic ambient pad (`Cmaj9 → Am9 → Fmaj9 → G6`) synthesized via `numpy` & mixed at `-15dB` under the voiceover.
4. **Motion, Captions & Compositing:** Python Pillow (`1080x1920` Ken Burns zoom/pan + Instagram Reels safe-zone captions) + `ffmpeg` (`imageio-ffmpeg` H.264 + AAC).

