# khybertraders / animalhealth.pk

## Before editing anything: verify the local checkout is current

This sandbox's container is ephemeral and gets reclaimed after periods of inactivity. When a
new container spins up, it has repeatedly been observed to restore the repo from a stale
filesystem snapshot instead of the true current state — the local branch pointer can sit many
commits behind `origin` even though `origin` itself is correct and current.

`git fetch` alone will NOT fix this: fetch only updates the `origin/<branch>` remote-tracking
ref, never your local branch ref. You must explicitly compare and pull.

**Run this before touching any tracked file, every session/turn:**

```bash
git fetch origin claude/website-improvements-tlKIS
git log --oneline -1                                        # local
git log --oneline -1 origin/claude/website-improvements-tlKIS  # remote truth
```

If local is behind, confirm it's a clean ancestor (safe fast-forward, nothing local to lose)
before pulling:

```bash
git log origin/claude/website-improvements-tlKIS..HEAD --oneline   # must be EMPTY
git pull --ff-only origin claude/website-improvements-tlKIS
```

If that log is *not* empty, stop and investigate — there's uncommitted/unpushed local work
that a fast-forward would strand. This has not happened so far (local has always been a strict
ancestor of origin), but don't assume it always will be.

## Branch / deploy model

- **`main`** — production-stable, intact. Never push here directly. The user merges
  `claude/website-improvements-tlKIS` into `main` manually, at their own discretion, or asks
  Claude to do it explicitly. Treat a request to merge as one-time, not standing permission.
- **`claude/website-improvements-tlKIS`** — where all Claude work happens. Deploy-from-any-branch
  is enabled on `deploy.yml` (`on: push:` with no branch filter, plus `workflow_dispatch:`), so
  every push to this branch goes live on `animalhealth.pk` immediately. This is deliberate
  (confirmed with the user) — there is no staging/review gate.
- **`sync_products.yml`** (hourly cron + `workflow_dispatch`) regenerates `/s/*.html`,
  `/c/*.html`, `sitemap.xml`, `sitemap.html`, `products.json` from Firestore, commits with the
  built-in `GITHUB_TOKEN`, and then explicitly triggers `deploy.yml` itself via `gh workflow run`
  (bot commits do not auto-fire other `push`-triggered workflows — GitHub's anti-recursion
  behavior — so this explicit trigger step is required and must not be removed).

## Verify before you deploy

For any change to `index.html`, `assets/cart.js`, or the `sync_products.yml` page generator:
render the actual change in a real headless Chromium browser (Playwright is installed at
`/opt/pw-browsers/chromium-1194/chrome-linux/chrome`) before pushing, not just a syntax check.
`animalhealth.pk`, Cloudinary, and most CDNs (Tailwind, Google Fonts, Font Awesome, GA4) are
blocked by this sandbox's network proxy — `firestore.googleapis.com` REST calls and
`registry.npmjs.org` are not. Patterns already established and working:

- Fetch real product data via direct REST calls to `firestore.googleapis.com` rather than the
  `firebase-admin` SDK (which needs gRPC, not just REST, and won't traverse the proxy).
- Stub `gstatic.com` (Firebase SDK) and CDN hosts via Playwright's `page.route()`.
- For anything that depends on real Tailwind utility classes (not just structural HTML), build
  actual CSS locally with `npx tailwindcss` (the `tailwindcss` npm package installs fine via the
  allowed `registry.npmjs.org`) and inject it in place of the CDN stub — a no-op Tailwind stub
  under-renders `hidden`/`fixed`/etc. and gives a misleading screenshot.
- Confirm zero *real* console errors (`ERR_TUNNEL_CONNECTION_FAILED` / `ERR_CONNECTION_RESET` on
  blocked-host images/CDNs are expected sandbox noise, not bugs).
- After pushing, do a final `git show origin/<branch>:<path>` spot-check against the actual
  deployed commit — don't just trust that what you tested locally is what got committed.

## Product photos (owner-approved standard, Dec 2026)

Every new product gets three images, uploaded by the owner in the admin panel
(products live in Firestore; writes need his login), in this order:

1. **Main photo** (1000x1000): `scripts/tools/product_photo.py`. Clean pack on white,
   product name at the foot in the pack's own label colour, and a faint diagonal pattern of
   **KHYBER TRADERS** (bold) · **animalhealth.pk** (thin), with a dot between them.
   - Never put the KT logo next to the web address: the owner said it read as
     "KTanimalhealth.pk".
   - The main photo has nothing else on it: no benefit text, badges or corner logo blocks.
   - Rejected along the way: a single faint centred mark, a solid logo under the pack, and the
     TopBrand-style header with corner logo. The seal and corner-ribbon variants were shown
     and not chosen.
   - Also save it as `images/packs/<slug>.jpg` and add the slug to `PACK_PHOTOS` in
     `scripts/pagegen_helpers.py` and `index.html` (a parity test checks they match), so the
     site shows it first.
2. **Benefits slide** and 3. **Dose slide** (secondary only): `scripts/tools/info_slides.py`.
   Urdu and English on separate lines, every fact from the label or the owner.
   The pack picture on the benefits slide carries the same faint diagonal KHYBER TRADERS ·
   animalhealth.pk mark (owner, Dec 2026), so a cropped-out bottle still shows the name.

How to make the clean pack photo:
- Prefer the owner's own studio shot on white.
- Otherwise cut the pack out of his poster with rembg (`silueta`; try `isnet-general-use` for
  white packs on busy grounds, then rebuild a solid mask), and put it on white.
- Whiten near-white backdrops and feather the edges so no grey box shows.
- Check at 200% zoom for halos and seams before using it.

Before deploying, look at the result on phone and laptop: no overlaps, label readable, name not
cut off.

## New products: the ready-to-save link

The owner adds products on his phone, where long forms are hard. So for a new product:

1. Make the three photos (main photo and info slides, above).
2. Put the slides in `images/products/` and the main photo in `images/packs/<slug>.jpg`.
3. Add an entry to `drafts/new-products.json`: category, name, description, pack sizes, `inStock`,
   `minQty`, and image URLs on animalhealth.pk.
4. Push, then give him `https://animalhealth.pk/admin.html?draft=<key>`. It opens "Add product
   (ready to save)" filled in; he checks it and taps Save. If the product already exists, the
   link only says so.
5. After he saves, check Firestore over REST (the product count goes up, and the name is found),
   run `sync_products.yml`, and send the live `/s/<slug>.html` link.

The same link can suggest new text for an existing product: an entry with `"update": true`,
`"match": "<exact product name>"` and `"desc"` opens that product for editing with the new
description (and `"images"`, if given) filled in. Nothing changes until he taps Save. Use it for
any change to product or medical text, which he must approve first. The keys in use are
`lsd-turkey`, `lsd-russia`, `ivomec-50`, `ivomec-500` and `utrosan-label`.

Minimum order per size (Dec 2026): a pack size can carry its own `minQty`. Set it in the admin
"Min" box next to each size's price; leave it empty to use the product's minimum. The cart
(`ktPackMin`), homepage cards and detail page (`ktMoqText`: "Minimum: 1 Litre 6 · 5 Litre 2")
and product pages (" · min 6" on the size button) follow it. Edit drafts can set `packSizes`
(key `alphacal-moq`).

If the owner says he saved but Firestore has nothing, the save failed on his phone.
- He uses the Brave browser, whose Shields can stall Firestore writes. `admin.html` now forces
  long polling and shows a red message after 20 s.
- In Firestore v10 compat, `experimentalForceLongPolling` must be paired with
  `experimentalAutoDetectLongPolling: false`, or `settings()` throws.

## Micro-interactions (named, Dec 2026)

AI tools do not add small craft details unless they are asked for by name. The owner asked for
this vocabulary to be used.

**On the site:** ask for these names and keep them.
- Homepage (`assets/cart.js`, "Motion" block):
  - **Skeleton handoff:** grey card outlines while products load, then the cards fade in.
  - **Checkmark draw:** on "Add", the tick draws itself next to "Added"; the tick on the "Your
    order is ready in WhatsApp" screen draws itself too.
  - **Number odometer:** the order-bar counts roll to the new number.
  - **Toast stack:** at most three messages, newest at the bottom.
  - **Delete collapse:** a removed cart row shrinks away.
  - **Tap pill glide:** the yellow pill slides between category chips, and the black pill
    between English and اردو on chart cards (`ktGlide`, `ktGlideFromLast` for lists that are
    rebuilt). A fallback keeps the chosen chart button black until the pill is placed.
- Admin (`admin.html`, "Motion" CSS):
  - **Button to progress:** the photo drop zone fills yellow with "Uploading photo 1 of 3 · 45%",
    using real XHR progress. Photos upload one at a time, so they keep the order picked (main,
    benefits, dose). Before, parallel uploads could reorder them.
  - **Hold to confirm:** "Delete product" needs a 1-second press (pointer and keyboard). A short
    tap does nothing.
  - **Drag lift:** a grip on each Reorder row. The row lifts with a shadow and the others make
    room. The arrows still work.

Admin login (Dec 2026, from a "soft login" reel; only the parts that help the owner on his phone):
- a real `<form>` with `autocomplete="username"`/`"current-password"`, so the phone's password
  manager saves and fills it;
- inputs at 16px, so iPhone doesn't zoom;
- a show/hide eye, and the email remembered on the phone (`kt-admin-email`);
- "Forgot password?" (Firebase reset email);
- plain-English errors, and a drawn tick on "Signed in".
The reel's neumorphic grey look, step-by-step fields and fingerprint art were judged decoration.

The WhatsApp send button disappears the moment it is pressed, so it gets no progress bar; the
confirmation tick draws itself instead.

**Judged not useful here** (decoration, or desktop-mouse only; most visitors are on phones):
dark mode wipe, text decode, avatar fan-out, carousel depth, magnetic button, velocity tilt,
liquid heart, origin-aware menu, toggle squash.

**Rules for any motion here:**
- Plain CSS and a few lines of JS, no animation library.
- Animate transform and opacity only, and keep each under about 0.3 s.
- Never delay adding to the order or sending it.
- Every animation stops under `prefers-reduced-motion: reduce`, and the result must still be
  correct.
- Test in Chromium at 390 px and laptop width, with reduced motion on and off.
- Check what the page shows after each step (for example, the order-bar count after a cart row is
  removed), not only that the animation ran.
