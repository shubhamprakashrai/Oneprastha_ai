# The Elite Estate by One Prastha — AI Growth Build Day Suite

A complete, sandboxed, brand-grounded AI Growth System built for **The Elite Estate by One Prastha** (Sector 91, Sonipat, Haryana).

## Quick Launch (1-Click or Terminal)
- **Option 1 (1-Click):** Double-click `START_HERE.bat`
- **Option 2 (Terminal):**
  ```powershell
  .venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8080 --reload
  ```
  Then open **http://127.0.0.1:8080**

## Modules Included
1. **Task 1 — Social Media AI Agent (`01_Social_Media_AI_Agent/`)**
   - `architecture_one_pager.html`: 1-page Media House blueprint (pipeline, tools, human gates, 1.5 FTE team, 13+ assets/wk, ~₹9,600/mo tool cost).
   - `approval_dashboard.html`: 5-slide `1080x1350` IG Carousel generator (3 layouts, 20 verified `oneprastha.com` photos/renders, local upload), Brand Guardrail Linter (`"gardens"` never `"greens"`, zero invented prices), 8-DM Omnichannel Overnight Inbox (Instagram, LinkedIn, YouTube) with Risk-based Bulk Approve, CSV audit export, and Webhook Dispatch bridge.
2. **Task 2 — Landing Page + Lead CRM + AI Voice Agent (`02_Landing_Page_CRM_Voice_Agent/`)**
   - `landing.html`: Luxury one-page Elite Estate site with verified HRERA IDs (`HRERA-PKL-SNP-785-2025`, `HRERA-PKL-SNP-899-2026`), EOI window (₹2L queue / ₹10L assured closing 27 Dec 2026), and Lead Form.
   - `crm.html` + `crm_service.py`: SQLite (`data/leads_crm.db`) + auto-synced CSV (`data/leads_crm.csv`) CRM with Gemini 3.5 Flash-Lite `Hot / Warm / Cold` scoring & instant brand-safe thank-you reply.
   - `voice_agent.html` + `voice_service.py`: Self-demo ~2-minute AI Voice Qualification Agent (`Aarav`) extracting Plot Size, Budget/EOI, Self-Use vs Investment, and Site-Visit Time with automatic CRM sync + Vapi JSON & webhook endpoint.
3. **Task 3 — AI Reel: "Build My Holiday Ghar" (`03_Build_My_Holiday_Ghar_Reel/`)**
   - `outputs/build_my_holiday_ghar_reel.mp4`: 27.5s vertical `1080x1920` Instagram Reel with 3-sec hook, AI-generated city/terrace scenes + verified One Prastha renders, neural TTS voiceover, ambient music bed, safe-zone captions, and mandatory End Card.
   - `reel_script_prompts_tools.md` & `reel_viewer.html`: Full timestamped script, prompts, tools, and browser player.
4. **Presentation Deck (`04_Presentation_Deck/presentation.html`)**
   - Interactive 5-slide presentation (~10 min per task) covering what was built, tools & prompts used, real engineering failures fixed, and next steps.

## Ground Rules Enforced
- **Sandbox Mode:** Zero live social publishing, zero paid ads, zero real phone calls.
- **Brand Truth (`shared/brand_knowledge.json` + `shared/guardrails.py`):** Verified facts only, `"gardens"` instead of `"greens"`, zero invented prices or approvals.

