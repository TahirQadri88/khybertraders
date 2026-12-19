---
name: "kt-pro-design-playbook"
description: "Use for any Khyber Traders / AnimalHealth.PK post or chart: professional layout, photo compositing, Urdu/English polish and self-review before Tahir sees it."
---

# Khyber Traders pro design playbook

Lessons from the OV Synch chart (Dec 2026, 24 rounds). Follow them from the first draft.

## Colour
- Brand yellow + black only. Accent colours (green, navy) were rejected. Emphasis comes from size, weight and a black or yellow fill.

## Layout
- One idea per block; large text (body >= 28 px on a 1080 canvas). Tips go in the caption, not the chart.
- Measure every gap in px: equal card padding, equal gaps, no dead zones, grids spanning the full card width.
- Day/step labels must read at phone width (calendar-page badges work well).

## Photos
- Sharp HD only (no 720 px video frames). Check the licence: a stock-agency watermark means a paid licence.
- Never crop animals: whole head, whole calf, no cut hooves.
- No boxed tiles, straight-line fades or diagonal slashes. A cut-out (AI mask) with a thin white sticker outline and soft drop shadow, with cut legs tucked behind a header rule, was approved.
- Clean mask edges (no grey fringe), checked at 200-300% zoom.

## Photo header styles Tahir likes (Dec 2026)
1. **Photo strip (first choice, vaccine chart look):** 2-3 HD photos side by side, full bleed across the top, about 15% of page height (about 230 px on a 1500 px tall canvas), 6 px yellow gaps between them.
   - Each panel shows whole animals: heads and ears inside the frame, faces never under a label. Give each panel a width that fits its photo's shape, and pre-crop the photo if needed (for example a portrait cow photo gets a narrower panel).
   - Small dark species pill near the bottom of each panel (COW / BUFFALO / GOAT; گائے / بھینس / بکری).
   - Fade only the bottom 15% into the page or header colour: a short, late fade, so the animals stay sharp and no olive band forms over the grass.
   - Top line (brand or kicker) as small white tracked text on a soft dark gradient at the very top, not a big pill over the animals.
   - Mirror the panel order for Urdu.
2. **Single cut-out (approved for OV Synch):** AI-masked animals with a thin white outline and a soft drop shadow, standing on the header rule, with cut legs tucked behind it.
- Rejected: straight-line fades, diagonal slashes, photo inside text, circle frames with pop-outs, boxed tiles.
- Reuse the repo stock (assets/stock/*: unsplash_buffalo_with_calf, unsplash_boer_goat_pasture, unsplash_two_goats_lush_green) and the owner's own photos before searching outside.

## Website product photos (owner-approved, Dec 2026)
Every product on animalhealth.pk gets three square (1000 px) images, in this order:
1. **Main photo:** the real pack, clean on white, with the product name at the foot in the pack's own label colour. Over it, a faint diagonal pattern of **KHYBER TRADERS** (bold) · **animalhealth.pk** (thin), with a dot between them, so the two read as separate names. Nothing else: no benefit text, badges or corner logo block. Never put the KT logo right next to the web address; the owner said it read as "KTanimalhealth.pk".
2. **Benefits slide:** KT lockup and the product name in the pack colour as a header. Five rows, each with an icon, the Urdu line, and the English line under it. Two content chips and a dark footer with AnimalHealth.PK and both phones.
3. **Dose slide:** one card per animal (English and Urdu names, the dose in big numbers), then how to give it and how to store it.
- The tools are in the khybertraders repository: `scripts/tools/product_photo.py` and `scripts/tools/info_slides.py`.
- Rejected along the way: a faint centred mark, a solid logo under the pack, a corner header block (TopBrand style), a seal, a corner ribbon, and the KT logo stuck to the web address.
- The owner's own dose sheet beats an older poster. When they differ, follow the newest sheet and drop what it leaves out.
- Never mix Urdu with English or Latin units on one line in a slide. Write "200 ملی لیٹر", not "200 ml", in an Urdu line, or the order scrambles.

## Ask for craft by name
- AI tools skip small details unless they are named.
- Name the device you want: "checkmark draw", "number odometer", "skeleton handoff", "toast stack", "delete collapse", "tap pill glide", "button to progress", "hold to confirm", "drag lift".
- Then judge each for the phone-first wholesale buyer. Desktop-mouse effects and pure decoration (magnetic button, velocity tilt, liquid heart, text decode) were judged not useful.

## Token budget
- Plan with the strong model; build and check with efficient ones. One reviewer agent per round, not several. Batch all fixes into one pass.

## Urdu
- Jameel Noori Nastaliq for text, Aslam for headings and labels (no digits in Aslam).
- Nastaliq reads smaller and lighter: make secondary text larger and near-black (~#302E29), and brand names Aslam bold.
- Mirror the layout and photo; same polish as English.

## Before showing anything
1. Use all relevant skills: khyber-traders-brand, typography-master, ui-color-palette-designer, design:design-critique, design:accessibility-review, taste_check.
2. Run 2-3 independent reviewer agents on the rendered PNGs (they see only the images).
3. Look at zoomed crops of every section in both languages yourself.
4. Save each version with a new filename (_vNN); Tahir's app caches same-name files.
5. Deliver one checked version, and say what each check caught.