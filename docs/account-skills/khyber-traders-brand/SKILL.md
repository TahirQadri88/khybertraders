---
name: "khyber-traders-brand"
description: "Use for any Khyber Traders, Animal Life Center or AnimalHealth.PK design: social posts, stories, posters, flyers, ads, web pages, apps or AI image prompts."
---

# Khyber Traders brand

Apply this whenever you make or review visual work for Khyber Traders (wholesale veterinary pharmacy, Karachi), Animal Life Center or AnimalHealth.PK.

**Source of truth (owner decision, Nov 2026).** The private repository **TahirQadri88/khyber-traders-reels-studio** is the single source of truth. Its `CLAUDE.md` and `docs/MASTER_SKILL.md` set the brand rules, type system, phones, audio rules and product facts. This skill covers **still designs**: posts, stories, posters, flyers, web. For any **video or reel**, use the `khyber-traders-reels` skill and the repository. If this skill and the repository ever disagree, the repository wins and this skill should be updated.

## Skills that work with this one
Map of every Khyber Traders tool: the `khyber-traders-hub` skill and `docs/TOOLKIT_MAP.md` in the repository. For still designs also use:
- `kt-pro-design-playbook`: layout, photo compositing and self-review before Tahir sees it.
- `typography-master`: font pairing, Urdu Nastaliq and Arabic setting.
- `svg-vectorizer`: a vector logo (the brand kit has none yet), pack labels as vectors, and the bundled Islamic SVG pack for greeting posts (Bismillah, ﷺ, Juma/Eid/Ramadan phrases, geometric patterns).
- `khyber-traders-reels`: anything that moves.

## Palette library (Coolors, Dec 2026)
20 curated 3-colour palettes from coolors.co's most popular list, filed by job (brand-near yellow/red/black, farm greens, earth and milk tones, clean medical, warnings). Full list with checked contrast: repository `config/kt_palettes.json` and `docs/STYLE_LIBRARY.md` (last section); picture in the Brand Kit artifact (Palettes group).
- The pack still leads: sample the product's pack first. Use a library palette when the pack gives no usable colours, and for greetings, Farm Ki Baat explainers, chart grounds, catalogues and app themes. It is also the quickest way to keep neighbouring posts from looking alike.
- Brand yellow + black stay the identity on every piece (logo, contact bar or one tab). Each entry says which of its colours brand yellow sits on.
- Product charts follow `kt-pro-design-playbook`: brand yellow + black only.
- Body text needs 4.5:1; where a palette's own pair is weaker, use #141414 or white for text.
- Never use the rejected kinds: neon pink, purple, pastel, candy (the owner's "not typical AI" rule).

## What the owner wants (read first)
1. **The palette comes from the product.** Every product post takes its colours from that product's own pack: the label colour is the accent, a dark and a light version of that hue are the grounds. Khyber Yellow is the brand's signature, not every post's colour.
2. **Not everything looks the same.** Use the template families below and rotate them. A feed of identical posts with only the product swapped is a failure.
3. **Professional templates with taste.** Each post should look like it came from a good agency's template set: strict grid, few colours, controlled effects, sharp cut-outs, real facts. Quiet minimal Swiss or Apple-style posts were rejected as weak; so were loud posts that redraw the pack or logo. The target is confident and polished.
4. **The reference look is Canva's Instagram product posters.** On 30 Oct 2026 the owner showed screenshots of Canva product-poster templates (perfume, skincare serum, fresh milk, juice bottles, headphones, handbag) and called the skill's output pathetic next to them. Match that level (see "Reference look" below). Flat slabs, a capital-letter headline on a coloured block and a floating pack with no scene are exactly what he rejected.
5. **Never fake the product or the logo.** The pack is always the owner's real photo, cut out, undistorted. The logo is always the supplied file. Generators and templates may supply scenery, props, podiums and backgrounds only; never the pack, label, logo, or any text that appears on the pack.

## Reference look (Canva product posters)
What the best templates share, and what every product post must now have:
- **A staged hero.** The real pack cut-out fills 55 to 70% of the canvas height. It stands on something (podium, plinth, stone, plate, hay bale, wooden board) with a soft contact shadow and, on glossy packs, a faint reflection. There is foreground and background depth: a prop in front of the pack's base and a softer prop or shape behind it.
- **A tonal ground.** Sage or olive for a green pack, terracotta or cocoa for brown, cream and gold for a gold pack, deep blue with a warm yellow for a milk-style pack. The ground is a soft lit gradient or lightly textured paper, never a flat block of brand yellow. A pale radial light behind the pack lifts it.
- **Scene props from the product's world.** Hay, wheat, grass, leaves, milk splash, water droplets, grain. Maximum three. They are photographic cut-outs or generated scene images, softly shadowed, never cartoon, never covering the label. Sparkle glints are allowed, sparingly.
- **Type with contrast.** One very large bold display (Archivo ExtraBold, condensed; or Poppins 800 as the fallback), set as the product name or one benefit, plus one accent word in Instrument Serif Italic, or a very light weight. The headline may sit partly behind the pack so the pack overlaps the letters; the product name must stay readable. The accent face is used for one word only. If Archivo or Instrument Serif files aren't available, use Poppins light against Poppins extra bold.
- **Information devices.** Three or four benefit callouts, each a small line icon plus a short line, set as chips or rows and joined to the pack by thin lines; a round badge for pack size or an owner-supplied offer; a pill button ("Order now") ; a footer with AnimalHealth.PK and the phone. All text is label or owner facts only; never invent a percentage, price or discount badge.
- **Allowed effects now:** soft shadows, reflections, glows, light gradients, paper texture, depth blur on props. Not allowed: hard drop shadows on text, neon outlines, clip-art, stickers.

## Canva reference templates (use the Canva connection)
The owner wants the best Canva product-photo templates used as the reference for every product post. What the Canva connection can and cannot do:
- **It cannot search public templates.** search-brand-templates only finds the owner's own Brand Templates and only for presentations, and search-designs only finds his own designs. Never claim to have searched Canva's public template library. Public templates come from the owner: he opens Canva, searches "product poster" with the Instagram Post filter (as in his screenshots), and pastes the link of the one he likes. A canva.link shortlink goes through resolve-shortlink first.
- **With a template link or design id:** call read-design for its text, page size and thumbnail. Study it and write a reference sheet before building: ground colour and light, hero size and position, what the pack stands on, props, headline size and font pairing, callout layout, badge, button, footer. Use its thumbnail as the benchmark when judging the render (the final check puts the two side by side). Take the structure and craft, never its sample product, stock brand name, sample claims, prices or logo.
- **To work inside Canva:** copy-design makes a working copy, then edit-design in a transaction can replace text with the owner's facts, recolour shapes to the pack accent and reposition elements. Show the owner a preview and get explicit approval before committing. Delete every sample claim, price, discount badge and brand name that is not the owner's.
- **The real pack and logo cannot be uploaded from this cloud session** (the upload URL is blocked by the network allowlist). So steps that need the pack or logo (replacing the template's product photo, placing the logo) are done by the owner in Canva, with the transparent cut-out and logo PNGs and the assembly sheet from Build step 6. Never fill the product slot with a generated or stock substitute.
- **Scenery only from Canva's generators:** generate-image or create-design may produce background, podium and prop scenes with no pack, no label, no logo and no text. The owner then adds the real pack.
- **Template rights:** use only templates the owner can use under his Canva plan (a crown means Pro). Do not copy template images or fonts into files outside Canva.
- **If the owner gives no template,** the benchmark set is the 30 Oct screenshots: green perfume on a podium with a price tag, tan face-wash tube on stone with leaves, serum with four callout chips, pink serum on a round plinth with feature notes, blue fresh-milk splash with ticks, juice bottles on a pale gradient, a serum with huge type behind the bottle, and a jar with a price badge and Order Now button.

## Assets
If this skill's folder contains `assets/` and `references/`, use them: logos in `assets/logos/`, fonts in `assets/fonts/`, photos in `assets/photos/` (licences in `assets/photos/PHOTO_SOURCES_and_licences.csv`), docs in `references/`. Otherwise read them from the Design System artifact "Khyber Traders" at https://claude.ai/artifact/KjB2Yi6tWs6ikjefDxWtj2 with the Artifact tool: text files by path (project/README.md, project/layout-system.md, project/typography-system.md, project/brand-voice.md, project/urdu-arabic-fonts.md, project/font-manifest.json, project/qa-brand-compliance.md, project/fonts/Poppins-400.woff2, -600, -800), and images by asset id, ONE id per call with `path` = the id.

Logo asset ids: lockup black 85c5e61404857f96ca7d238c8c01aed7 (on light or yellow grounds); lockup yellow 34e743d0475c6855288063887d007b43 (on dark grounds); lockup white 0987c0a3f3e804322a6369e6a2ce8b8b; monogram black 63f2b60fcddd8804e206d6b87d0e2cef, yellow 6fed9dc0a2b46c28513e6929eedea4e9, white 28c72f58fe8854c847b13ffdd6493539; original master d78d3f2d7d8b4e613be87b9172f23820 (its yellow is about #FEF703; keep it on its own square). The supplied SVG logo is a PNG inside an SVG wrapper, not a vector.

Photo asset ids (2000 px): KT001 c0810d3c0a2c70e97e4ac78736afbdf3 Brahman calf; KT002 19fc56bd3904f023d929ba4252d7b0cd Brahman herd B&W; KT003 60f32d2e9a6f4a36d2f7f48b3cac6e58 Angus close-up; KT004 4b6a97917a96dd8f7c0cb4dfcf01b331 black cow and calf (best cut-outs: calf, cow head); KT005 08a19d69d72b49cae34ad48460dcf7c5 cows at barn rails; KT006 8a1b3d2aa6a89e255aa0fd1e4e66e6f5 Holstein barn; KT007 7d2d478ce5be809fff655ab33083865e cows and calves in pen; KT008 617da36639ccf3c65646b35146c16d66 farmer hand-feeding; KT009 9a8e4d6d77a418045bf2e68121af4c30 milking buffaloes, Karachi; KT010 d026229d75154ad0c4556605d9f44f00 milking machine; KT011 53d22a32a63dc5321c8e05a69fa32b16 goats on hay (busy); KT012 ccacc845a042e4446de50e18f0507778 goat herd on hillside; KT013 83f100b7e3adc2cd0daccf8a6c00d24e goat at trough (no cut-out); KT014 b85151fd3276be461aa3329a0a1a9c8d sheep flock; KT015 be66f2799f16d9429b6573335424a871 sheep portrait (good head cut-out; second sheep behind); KT016 491f25e1416e132e55f218a51396df9c shepherd with lamb; KT017 1e9cf6da77928b0a62039d438c326c66 buffalo herd, Sindh; KT018 0f03f9be2c14c3fa629de933fbe0000e brown cow grazing; KT019 27a2a52817aa64e9b5e4c40a615ad258 dairy cows resting; KT020 038e83aaeacf5b48e55b3a05319d15dc black cattle herd; KT021 86aef6bbdf216324449a5f0e9ac36082 cows at trough; KT022 fed6fd5ea6fd4fbcc7ce15367a2d2819 farmer with fodder; KT023 f0cbc018616791f5093bee60ee129067 white cow grazing; KT024 7027ffa9e898e2dbb6a40223850efa38 sheep in meadow. Full-bleed photo posts (T3) can use any of these; a clean goat photo for cut-outs is still missing, so ask for one.

## Palette from the product
1. Cut the pack out (see Build), then sample it. With the skill folder: `python3 references/palette_from_pack.py PACK.png` prints accent, secondary, deep, tint, mid, ink and contrast ratios. Without it, do the same by hand: group saturated pixels by hue, take the biggest saturated hue (the label, not the cap), and use the lit, saturated part of it, not the shaded side.
2. Check the accent against the real label by eye. Example: Trifas label is about #F39F29 (orange), cap red about #BF3432; deep #2B1F0D, tint #FCF5EB, mid #8F5C14.
3. Build the post from: one ground (deep or tint), the accent, one neutral (white or black). The secondary appears once at most (a badge, a rule).
4. Khyber Yellow #FFF200 appears as the brand signature: the logo itself, and a yellow tab or pill only when it sits well with the accent (yellow, orange, gold, green, black packs). With reds, purples, blues or pinks, keep yellow out of the layout and let the logo carry it on a neutral area.
5. Contrast: text 4.5:1, or 3:1 for bold text 28 px and above. If a pair fails, change lightness, not hue. Black on yellow; yellow text only on dark grounds.
6. A neutral pack (white, grey, black only) uses brand black, bone and Khyber Yellow.

## Template families
Shared: 72 px margins, 12 columns, 24 px gutter, 8 px spacing steps, four type sizes at most on a post (display, sub, body, label), one icon style with a 3 px stroke. Sizes below are for 1080 x 1350. Full detail: `references/9_Template_Families.md` when present. Every family inherits the Reference look above (staged hero, tonal ground, soft shadow, props); the lines below say what differs.

- **T1 Retail Hero** (launch, hero product): deep ground; accent glow and one or two thin rings behind the pack; accent tab with logo top-left; product name 150 to 170 px in the display face (Archivo ExtraBold) in accent; form 64 to 72 px white; one-line use in caps 28 to 30 px; composition pill in accent; four feature rows (84 px ring, line icon, 28 px white line, 34 px bold accent line); pack about 900 to 950 px tall with a pack-size badge; real animal cut-outs at the foot with one or two 24-degree accent slashes; accent contact pill. Three effects at most.
- **T2 Studio Shelf** (trust, clinical, dealer): tint ground; pack about 820 px tall left of centre standing on a deep plate or podium (bottom 30%) with a soft contact shadow; sentence-case headline 72 to 88 px in deep, two lines; three spec chips (label 24 px caps in mid, value 40 px deep); small black lockup; contact on the plate. No glow; whitespace and the soft light are the effect.
- **T3 Field** (season, use case): real livestock photo full bleed on the top 60%, cropped hard; deep band below with headline 72 to 96 px white and an accent sub line; pack about 620 px tall overlapping the photo and band edge; one accent slash at most.
- **T4 Split** (announcement, now in stock): 46/54 vertical split with a 24-degree cut; left solid accent with product name 120 to 150 px in ink and two short facts; right tint with the pack about 760 px tall; deep contact strip.
- **T5 Dose Card** (dose, withdrawal, how to use): white or tint ground; deep header strip; table species | body weight | dose with 84 px rows, 2 px rules in mid, right-aligned digits, accent header row; withdrawal and storage lines; caution block with a red bar only if the label has one; small pack thumbnail. Values only from the label.
- **T6 Typographic** (reminder, price update, one fact): accent or deep ground; one fact set huge at 220 to 360 px ("1 Litre", "5% + 3.75%", "Rs. [owner's price]"); one 34 px context line; small pack bottom-right; no effects.
- **T7 Carousel** (education): cover in T1 or T2, then composition and indications, dose (T5), withdrawal and storage, contact. Same palette, grid and logo position throughout, a small slide counter.
- **T8 Podium Showcase** (hero product, launch, premium feel; the Canva serum and perfume look): tonal gradient ground with a pale radial light; a round or stepped podium in a lighter and a darker shade of the ground, drawn with gradients and a soft contact shadow; pack 900 to 1000 px tall standing on it; one or two props leaning in front of the base; oversized product-name headline 150 to 200 px partly behind the pack with one accent word in italic serif; four callouts joined by thin lines; pill button and contact footer.
- **T9 Splash and Props** (milk replacer, powders, liquids, feed; the Canva fresh-milk and juice look): bold ground (deep blue, green or the pack accent) with a warm lower band; the real pack centred and large; a splash, grain spill or hay cut-out wrapping the base and passing behind the pack; headline 120 to 160 px in two lines; two or three benefit rows with ticks; round badge for pack size; pill button and contact line. Splashes and spills come from real or generated scene images, never drawn as clip-art.
- **T10 Product Info Sheet** (one post that sells and instructs: hero, benefits and dose together; modelled on the owner's Clostrum post, Oct 2026). Top to bottom on 1080 x 1350:
  - **Two-zone ground:** deep pack colour on the top half, bone or cream below, split by a soft diagonal swoosh in the pack's secondary colour (gold on Clostrum). Large faint rings in the top corner for depth.
  - **Eyebrow pill** at top-left: glassy outline pill, small accent dot, category and target in spaced caps ("COLOSTRUM SUPPLEMENT · NEWBORN ANIMALS"), about 26 px.
  - **Product name** huge in white heavy display, about 150 to 180 px, one line.
  - **Withdrawal badge** top-right: glass card (white at about 10% with a thin light border), small caps label, value large in the secondary colour ("0 Days"). Only when withdrawal is on the label.
  - **Ingredient chips:** one row of three or four white pills, each with a tick in a filled circle in the pack colour, 26 to 28 px text.
  - **Hero:** the real pack photo (the open display box with its syringes works well) on the left, about 45% of the width, with a round pack-size badge in the secondary colour overlapping its top corner ("30 mL").
  - **Benefit cards** on the right: three stacked white cards with soft shadow, each with a tinted square icon tile (line icon), a bold coloured title (32 to 36 px) and a grey one-line benefit (26 to 28 px). Each card may take its own colour (pack colour, orange, blue) so they read as separate points.
  - **Dose block:** a "DOSAGE" heading in deep pack colour; a red pill on the right only for a critical timing instruction from the label ("1st dose within 1–5 hours of birth"); then one card per species, each with a coloured header tab (species name, white), the dose huge (about 90 px, tight tracking), the practical measure under it in the tab colour ("½ Syringe"), a dashed divider, and the follow-up doses in grey.
  - **Footer band:** deep pack colour with a thin three-colour stripe on top (red, gold, pack colour); monogram tile and "Khyber Traders" with the line "Wholesale Veterinary Pharmacy — Karachi" on the left; AnimalHealth.PK bold on the right above a dark pill with a green dot and the phone.
  - Exceptions this family allows: up to three category colours (one per benefit card or species tab: pack colour, gold or orange, blue), and red for one must-do timing pill as well as cautions. Everything else follows the Reference look and Fixed rules. Every figure from the label or the owner.
  - Lessons from the post: give the practical measure next to every dose (fraction of a syringe, cap, sachet), because farmers dose by the pack, not by ml; put withdrawal where it is seen first; a species card grid reads faster than a dose table on a phone; the open retail box shows the pack count and looks like stock in hand.

Choosing and varying: pick the family by the post's job. For a product with a dose people get wrong (newborn supplements, dewormers), T10 is the first choice. Do not repeat the previous post's family for the same product. In a batch, neighbouring posts differ in family, ground (dark or light) and hero crop. For a new post, render quick thumbnails in three different families, compare, refine the strongest, and offer the other two as alternatives.

## Build method
1. Ask for the product pack photo or render at full resolution. Under about 1000 px tall it will look soft; say so. Never build a product post without the real pack photo.
2. Cut out the pack and animals with rembg using the `silueta` model (`u2netp` is rough; `isnet` and `u2net` downloads fail through the proxy). Alpha matting for animals, keep the largest connected component, fill holes. Crop the source wide enough that the subject is not sliced by the crop edge. Remove background animals by component, never with a rectangle.
3. Run the palette step. If the owner supplied a Canva template link, write its reference sheet first (see Canva reference templates). Write HTML at the exact canvas size (1080 x 1350 feed, 1080 x 1920 story, 1000 x 1414 A3 ratio, 800 x 1131 A4 ratio) with @font-face pointing at the Archivo, Manrope and Instrument Serif files (Poppins as the fallback). Build the staged scene with layered elements: ground gradient, radial light, podium shapes, props, contact shadow (a blurred dark ellipse under the base), reflection (a flipped, faded copy of the lower pack), pack, foreground prop, text. Render with Playwright, look at the PNG, fix, repeat.
4. Check before delivering: nothing wraps by accident (white-space: nowrap on the phone), no rectangle edges or halos on cut-outs, no muddy plinth shading on the pack base (lighten it), animals' faces visible, grid alignment, the pack sits on its podium with a believable shadow, props never cover the label, effects within the Reference look.
5. Deliver the PNG with SendUserFile. For print: 300 dpi, 3 mm bleed, and say the logo is raster.
6. Canva: this cloud session cannot upload files to Canva (the upload is blocked by the network allowlist), so the real pack and logo cannot be placed there from here, and Canva's generator must never be asked to draw the pack. When the owner wants the result inside Canva, deliver a Canva handoff: the transparent pack cut-out PNG, the transparent logo PNG, the finished reference PNG, and a short assembly sheet (canvas size, ground colours with hex, podium and prop description, every text with font, size, colour and position). With the Canva tools connected, follow the Canva reference templates section.
7. Urdu and Arabic go in the layout, never inside an AI-generated image.

## Product facts on file
These mirror `docs/MASTER_SKILL.md` section 6 in the repository. When working with the repository, read them there; if the two differ, the repository wins.
- **Trifas Suspension** (Leads Pharma): 1000 ml (1 Litre) only; never show other sizes or two different-size bottles. Each 100 ml: Triclabendazole 5.0 gm, Levamisole HCl 3.75 gm (5% and 3.75%). Usable label claims: treatment and control of parasitic gastroenteritis and bronchitis (round worms) and all immature and adult stages of liver fluke (F. hepatica, F. gigantica); controls diarrhoea caused by worms and flukes; can be safely given to young or pregnant animals; single oral administration. Dose: sheep and goat 2 ml per 10 kg; cow and cattle 25 ml per 100 kg; 2 ml for each further 10 kg. Withdrawal: milk 7 days, slaughter 28 days. Never write "No diarrhoea after use".
- The owner's high-res Trifas render (two bottles on a white plinth) is AI-made: the front label is right, the back label text, dose table and withdrawal figures are wrong. Use the front bottle only.
- **Clostrum** (Vemedim; from the owner's Oct 2026 post, check against the label before reuse): colostrum supplement for newborn animals; 30 ml oral syringes in a display box. Contains colostrum and egg yolk antibodies, vitamins, zinc and iron, probiotic. Benefits used: antibodies for stronger immunity and growth; probiotic restores healthy gut flora; vitamins and minerals for better absorption. First dose within 1–5 hours of birth. Calves 15 ml (½ syringe), 2nd dose after 5–6 h; lambs and kids 7.5 ml (¼ syringe), 2nd dose after 5 h; foals 15 ml (½ syringe), 2nd after 5 h, 3rd 12–18 h after the 2nd. Withdrawal 0 days. Palette: deep green #146B3A-ish ground, gold secondary, cream lower zone (sample the pack to confirm).
- Other products: brand-voice.md (or references/4_Voice_and_Claims.md). Hepta Sef has a purple label, so its palette is purple even though purple is otherwise not a brand colour.

## Greeting and occasion posts (Juma, Eid, Ramadan, etc.)
Learned from the Juma Mubarak session, 27 Nov 2026.
- **No pack is needed.** Use brand black #141414, Khyber Yellow #FFF200 and bone #F6F3EA. The footer is a black band with the yellow lockup on the left and AnimalHealth.PK plus both phones on the right. Leave dates off so the post can be reused every week.
- **"Not typical AI" (owner's words).** He rejected neon glows, sunset gradients, floating stars, glowing crescents and a plain centred arch with a crescent. Aim for crafted work: paper-cut layers with real soft shadows and fine grain, editorial type, and one clear visual metaphor.
- **Creative brief keywords he gave** (Pinterest): product benefit conceptual ad, surreal product photography, visual metaphor advertising, impossible product composition, creative product manipulation. Use them as thinking prompts and execute them with craft, not with glow effects.
- **The idea he liked most: "The Week".** Seven day-cards (MON–SUN) in muted stone tones, with Friday lifted out in yellow. Variations he approved:
  - Friday standing as a yellow mihrab card with a long table shadow while the other days lie flat.
  - A bookshelf of seven day-books with Friday's yellow book pulled out and leaning.
  - A tear-off desk calendar with Thursday's page torn off on the table and a yellow FRIDAY page showing a big جمعہ.
  Build on this concept for future greeting posts.
- **Fonts he asked for in some ideas:** Montserrat (Google Fonts, OFL) and Aslam (from the brand-kit artifact, project/fonts/Aslam.ttf) for big Urdu display words such as جمعہ / جمعہ مبارک. Pair them with Instrument Serif Italic for one accent word ("Mubarak"). Aslam has no digits, so never use it for numbers.
- **Text:** use a short dua in your own wording (e.g. اللہ تعالیٰ آپ کو خیر و برکت اور صحت و عافیت عطا فرمائے). Never quote a hadith or ayah on a post unless it is verified first. Break Urdu lines by meaning: here the break goes after برکت, never leaving اور at the end of a line. Give Urdu and English captions in separate copyable blocks.
- **Workflow:** show two or three distinct ideas side by side, then refine the one he picks. Before sending anything, "use eyes": zoom into crops and fix every overlap, wrap, font fallback, broken character and cramped gap. Then tell him in one short list what was fixed.

## Font combinations (owner-approved, Nov 2026)
The owner likes **Montserrat**. Make it the first choice for English display and labels on greeting and brand posts. Tested combinations, best first:
1. **Montserrat Echo (his favourite).** Montserrat Black 900 for the big word, tracking -4%, line-height 0.8. Repeat it three times: outline at 22% yellow, outline at 50% yellow, then solid yellow. Pair it with Montserrat Light 300, all caps, wide tracking 0.5em ("M U B A R A K"), plus an Urdu display word in **Aslam** on the same row. Use Noto Nastaliq for the running Urdu line. Set on a black ground.
2. **Aslam poster.** A big Aslam Urdu headline (about 160–190 px, one line, no wrap). Under it, Montserrat ExtraBold 800 caps tracked 0.3em ("JUMA MUBARAK"), a short black rule, and the Nastaliq dua. Black on Khyber Yellow inside a thin black frame. Montserrat 700 eyebrows tracked 0.32em in the corners.
3. **Montserrat + Instrument Serif.** Montserrat Black 900 headline ("JUMA") over one Instrument Serif Italic accent word ("Mubarak"), on a bone ground. Used on the bookshelf and calendar posts.
4. **Archivo + Instrument Serif + Montserrat labels.** Archivo Black condensed to 86% for the headline, an Instrument Serif Italic accent word, and Montserrat 700 tracked caps for eyebrows and day labels.
5. **Arabic calligraphy lead.** A huge Amiri Bold Arabic word (no harakat at display size), Montserrat 600/700 tracked caps for the small English word, and an Instrument Serif Italic accent.

Rules for combining:
- Use one display face and one supporting face per post, plus one Urdu face. Never two similar sans fonts side by side.
- Weight contrast does the work: Montserrat 900 against Montserrat 300, never 600 against 700.
- Wide tracking (0.3–0.5em) only on short all-caps words. Tight tracking (-3 to -4%) only on big display words.
- Aslam is for Urdu display words only. It has no digits, and it is not for body text.
- Running Urdu goes in Nastaliq (Jameel Noori, or Noto Nastaliq on the web).
- Contact footer: Poppins 700 for AnimalHealth.PK and Manrope 500 for the phone numbers.
- Montserrat files come from Google Fonts (OFL): Montserrat[wght].ttf. Aslam is project/fonts/Aslam.ttf in the brand-kit artifact.

## Website (animalhealth.pk) photos and motion
- **Product photos:** the main photo is the clean pack on white, with the product name in the pack colour and a faint diagonal "KHYBER TRADERS · animalhealth.pk" pattern. The benefits and dose slides are the 2nd and 3rd images. Full rules and tools are in `kt-pro-design-playbook` and the khybertraders `CLAUDE.md`.
- **Motion on the site:** small named micro-interactions only (skeleton handoff, checkmark draw, number odometer, toast stack, delete collapse, tap pill glide; in admin: button to progress, hold to confirm, drag lift). Plain CSS, under about 0.3 s, never delaying an order, and off for reduced-motion users. No decorative motion.

## Fixed rules
- **No female characters (owner, Nov 2026):** no women or girls in photos, illustrations, scenes or mascots, and no female voice in any motion version.
- **Audio (any motion version of a design):** voice-over plus non-musical sound effects only. **No music, ever.** Use the `khyber-traders-reels` skill for anything that moves.
- Brand colours: Khyber Yellow #FFF200, Black #000000. Neutrals: bone #F6F3EA, charcoal #141414, stone greys #E7E3D8 #BDB8A9 #6B675C #4A463D. Signal red #B42318 for cautions only. Product colours as derived above. Key green #00B140 only in chroma-video overlays.
- Type (the repository's brand type system, owner playbook Nov 2026):
  - **Display:** Archivo ExtraBold, condensed to about 78% width.
  - **Body:** Manrope.
  - **Accent:** Instrument Serif Italic, single keywords only.
  - All three are OFL and bundled in the repository's `fonts/`.
  - **Fallback:** Poppins 400, 600 and 800, which also matches the wordmark.
- Minimum 28 px for body on a 1080 canvas; the credit line in the contact bar may go to 21 px. 8.5 pt in print, 14 px on screen.
- Numbers: Latin digits in the body or display face for phone numbers, prices, percentages, dates and pack sizes, in Urdu layouts too. Phones: **0335 2999006 and 0310-2999262**, both by default. Use one only when the owner says so for that design. Use 0313 2736963 (Animal Health Division) only when the owner asks for it. Prices as Rs., right-aligned in columns; never invent a price, discount or was/now figure.
- Urdu: Jameel Noori Nastaleeq by default, about 1.4 times the English size beside it, line height about 1.9; web uses Mehr Nastaliq Web 3 or Noto Nastaliq Urdu; one heavy line may use Aslam (no digits); Arabic and Quranic text in Al Qalam Quran Majeed, copied from a trusted source. Never mix Urdu and English in one line.
- Font licences: only Archivo, Manrope, Instrument Serif, Poppins, Mehr and Noto are cleared for web (all open licence). Jameel, Aslam, Al Qalam and Al_Mushaf are for exported designs only until the owner confirms rights.
- Technical sheets and dose cards: composition, dose, withdrawal and cautions copied exactly from the label; a value not on the label means the row is left out. Red only in the caution block.
- Formats: 1080 x 1350 feed, 1080 x 1920 story or video (keep the top 270 px and bottom 380 px clear), A4 and A3 print with 3 mm bleed. Contact at the foot.
- AI-made backgrounds or video: use the prompt templates in ai-tool-brief.md (or references/1_PASTE_THIS_BRIEF.md); never let a generator draw the pack, logo or text.
- Logo: supplied files only.
  - Never redraw it, stretch it or add effects.
  - Use the supplied black, yellow or white lockups. Or, by owner decision (Nov 2026, as in the repository), fill the master logo's alpha mask with one palette colour. The shape never changes.
- Pack: the real pack image only, undistorted, MRP removed. No AI-redrawn packs, no regenerated or relabelled packs, no pack mock-ups from templates.
- Animals: real photos, cleanly cut. Name a breed only where the source confirms it (Brahman KT001, KT002; Angus KT003).
- Claims: every line traceable to the label or the owner. No health or yield promises beyond the label, no invented testimonials, no emoji, no WhatsApp logo (plain phone icon).
- Avoid: cartoon stickers, clip-art, text over busy photo areas, props that cover the label, effects that make the pack look fake, flat yellow slabs as the default look, and the generic AI look (neon glow, sunset gradients, floating sparkles).

## Check before finishing
At phone size, put it next to the Canva product posters the owner admires (the template he linked, or the 30 Oct screenshots): does it hold up? Which family is it, and is it different from the last post? Does the palette match the pack? One clear hero, standing on something, with a believable shadow? Props from the product's world, not covering the label? Grid alignment and spacing consistent? Product name readable at a glance, pack sharp and untouched, faces visible, phone on one line, every figure matching the label? Then, with the skill folder, run `python3 references/check_brand.py .` from the skill root and review `references/8_QA_Checklist.md`; this file wins where they differ.

## Known gaps
No vector logo, no CMYK or Pantone values, wordmark typeface unconfirmed (Poppins is a visual match), few clean pack renders, no goat cut-out, product facts on file only for Trifas plus brand-voice.md, no Animal Life Center or AnimalHealth.PK logos, no editable Canva templates, no ready prop library (hay, grain, splash, leaves cut-outs), no way to search Canva's public templates from the connection (the owner supplies links), Urdu layouts untested on real phones.