# khybertraders
Official Website of Khyber Traders (Wholesale Vet. Pharmacy) Karachi [AnimalHealth.PK]

## Architecture

- `index.html` — public site, reads products live from Firestore
- `admin.html` — password-protected product/category admin panel (Firebase Auth + Firestore)
- `policy.html`, `404.html` — standalone static pages (returns/delivery policy, not-found page)
- `s/*.html`, `c/*.html` — static pages carrying per-product/per-category Open Graph preview
  tags (product photo / branded category card) so WhatsApp link previews render correctly
- `scripts/generate_pages.py` — generates `s/`, `c/`, `images/og/`, `products.json`,
  `sitemap.xml`, and `sitemap.html` from Firestore. Pure helpers it depends on
  (slug/title/price formatting, icon mapping) live in `scripts/pagegen_helpers.py` so they can
  be unit-tested (`scripts/test_pagegen_helpers.py`) without needing Firestore credentials.
  `scripts/test_js_python_parity.py` cross-checks the JS copies of that slug/title logic in
  `assets/cart.js` and `admin.html` against the Python version, since those can't share a
  single source (see that file's docstring) but have drifted before.
- `scripts/validate_output.py` — structural sanity check run on the generator's output
  (valid JSON/XML, matching slugs, no truncated/malformed HTML) before it's committed.
- `scripts/generate_product_links.py` — regenerates `product-links.md`/`-whatsapp.txt` (a
  shareable list of product/category links) from `products.json`; run by hand when needed.
- `.github/workflows/sync_products.yml` — hourly job (also `workflow_dispatch`) that runs the
  above on the `claude/website-improvements-tlKIS` branch (not `main` — that branch is where
  active development and the live product data both currently live; see that workflow's
  checkout step), then commits, mirrors the generated files onto `main`, and triggers deploy.
- `.github/workflows/deploy.yml` — publishes the repo to GitHub Pages (`animalhealth.pk`) on
  every push to *any* branch (deliberately no branch filter, so every branch deploys live —
  see `CLAUDE.md`), plus `workflow_dispatch`.
- `.github/workflows/preview.yml` — on push to a `claude/**` branch, deploys the whole repo
  (per `firebase.json`'s `hosting.public: "."`) to a Firebase Hosting *preview channel*, for
  reviewing in-progress changes. This is a separate deploy target from production — GitHub
  Pages (`deploy.yml` above) is what actually serves `animalhealth.pk`.
- `assets/fonts/` — Playfair Display, Manrope, Font Awesome Solid, bundled so category-card
  rendering in CI has no external font dependency
