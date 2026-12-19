---
name: "khyber-traders-hub"
description: "Start here for any Khyber Traders / Animal Life Center / AnimalHealth.PK job: the map of every tool (repos, apps, skills, brand kit, channels) and which one to use for what."
---

# Khyber Traders toolkit: the map and the router

This skill holds no rules of its own. It tells you which tool does the job and where its rules live. The private repository **TahirQadri88/khyber-traders-reels-studio** is the single source of truth for brand, product facts, phones and audio rules; if anything here disagrees with it, **the repository wins**. The full map with the reasons for each link is `docs/TOOLKIT_MAP.md` in that repository.

Owner: Tahir. He is not a coder and works from a phone: reply in short plain English with a short Urdu summary at the end, decide and act, never show him code.

## 1. Which tool for which job

| He asks for | Use (in this order) |
|---|---|
| A reel, Short, Status video, voice-over, video plan | `khyber-traders-reels` (routes to the repository, `/kt-reel`), then the video craft skills in section 2 |
| Approval of on-screen text before a render | `caption-approval-form` (the repository's hash-locked text sheet is the gate) |
| His own clip with his voice: captions, cut points | `whisper-transcribe`, then `pro-video-editor` |
| Sound for a video | `sfx-sound-design` (no music, ever) |
| A delivery / dispatch / coverage map in a video | `map-animation` (end point "Customer" when no city is given) |
| A post, story, poster, flyer, product chart, greeting post | `khyber-traders-brand`, then `kt-pro-design-playbook` (layout and self-review), `typography-master` (fonts, Urdu/Arabic) |
| A logo, pack label or calligraphy as a vector; Islamic graphics (Bismillah, ﷺ, patterns) | `svg-vectorizer` (bundled Islamic SVG pack, CATALOG.md first) |
| Colours for a post, greeting, explainer or app theme | the pack first (`khyber-traders-brand`), then the Coolors palette library (`config/kt_palettes.json` in the repository), `ui-color-palette-designer` for full app themes |
| Website or product page change (animalhealth.pk) | repository `TahirQadri88/khybertraders`; read its `CLAUDE.md` first (branch `claude/website-improvements-tlKIS` holds live work) |
| A new product for the website (photos, description, getting it saved) | repository `TahirQadri88/khybertraders`: main photo with `scripts/tools/product_photo.py`, benefits and dose slides with `scripts/tools/info_slides.py`, then a ready-to-save link `admin.html?draft=<key>` (entry in `drafts/new-products.json`). Rules: its `CLAUDE.md`, "Product photos" and "New products". He only checks and taps Save; then run the product sync and send the live link |
| Website animations, small UI polish | the khybertraders `CLAUDE.md` section "Micro-interactions": ask for each by name. Live: skeleton handoff, checkmark draw, number odometer, toast stack, delete collapse, tap pill glide (homepage); button to progress, hold to confirm, drag lift (admin). Plain CSS, reduced-motion safe, no library |
| Invoices, estimates, dispatch notes, receipts, ledgers, thermal printing | repository `TahirQadri88/AnimalHealthPKApp` (React + Firebase); read its `CLAUDE.md` before touching print geometry |
| Godown stock count, zakat closing | repository `TahirQadri88/khyber-stock` (live at khyberstock.pages.dev, Cloudflare Pages + D1); deploy only by pushing to `main` per its README |
| Livestock weight calculator | repository `TahirQadri88/pakistan-livestock-weight-app` (tahirqadri88.github.io/pakistan-livestock-weight-app); read `DESIGN.md` first |
| Delivery tracking (riders, rickshaws) | `TahirQadri88/MazdooriApp` (Rides & Dispatch module is planned, not built) |
| Security check before an app goes live | `vibe-app-security-audit` |
| Brand files: logos, fonts, photos | Design System artifact "Khyber Traders" (claude.ai/artifact/KjB2Yi6tWs6ikjefDxWtj2) |

Retired: `khyber-traders-video` (redirects to `khyber-traders-reels`). Separate and not part of this toolkit: "OS Video Editing" on Owais's repository.

## 2. How the tools connect (hand-offs)

**Video:** brief and facts (repository) -> script -> `caption-approval-form` / text sheet approved -> voice (his recording or Google AI Studio WAV) -> `whisper-transcribe` word timings -> render in the repository with `pro-video-editor` craft, `typography-master` on-screen type, `sfx-sound-design` sound, `map-animation` maps, `svg-vectorizer` logo/pack layers -> the repository's review scripts -> thumbnail and covers (`khyber-traders-brand`) -> captions as copyable blocks, Urdu and English separate.

**Website product:** pack photo or poster and price from the owner -> clean pack on white -> main photo (diagonal KHYBER TRADERS · animalhealth.pk, product name in the pack colour) -> benefits and dose slides (Urdu and English on separate lines, label facts only) -> ready-to-save admin link -> he saves -> sync -> live link.

**Still design:** product facts (repository `docs/MASTER_SKILL.md` section 6, or the owner) -> pack photo and palette (`khyber-traders-brand`) -> layout (`kt-pro-design-playbook`) -> type (`typography-master`) -> vectors and Islamic art (`svg-vectorizer`) -> check by eye -> send.

**Business data:** the website (Firestore products, `products.json`, product pages `s/<slug>.html` with WhatsApp previews), the accounting app (Firestore) and the stock app (D1, item master from the Oracle export) each keep their own item list today. Link a reel or post to its product page on animalhealth.pk when one exists. Do not merge the three lists without the owner's decision.

## 3. Channels (where work goes out)

WhatsApp is the main sales channel ("Khyber Traders Online"; numbers and hours are in the repository). Also: WhatsApp Channel, YouTube @AnimalHealthPK, Instagram @animalhealthpk, Facebook animalhealthkhi, TikTok @ktvet1, website animalhealth.pk. Reseller versions of videos carry no Khyber Traders branding at all. Best posting time: weekday evenings, 7:30 to 9 PM PKT.

## 4. Keeping the map true

When a tool is added, renamed or retired: update `docs/TOOLKIT_MAP.md` and `account-skills/` in the repository in the same commit, then give the owner the updated skill to save. Never let an account skill and its repository copy drift: the newer text wins, merged into both.