import os, re, json, urllib.parse, tempfile, html as H
from datetime import datetime, timezone
from pagegen_helpers import get_clean_slug, parse_price_num, cat_title, truncate_meta, cld_optimize, icon_for, charts_html, CHARTS, wa_desc_html, fmt_price, strip_emoji, PACK_PHOTOS
from pagegen_helpers import cat_urdu, price_text, seo_product_title, seo_product_desc, seo_category_title, seo_category_desc
from pagegen_helpers import chart_text_html, RESOURCE_SEO, schedule_link_html
from pagegen_helpers import REDIRECTS, redirect_page_html, CONTENT_UPDATED, rotated_related

BASE_URL = "https://animalhealth.pk"
TODAY = datetime.now(timezone.utc).strftime('%Y-%m-%d')

# --- Firebase service account is required. The old Google Sheets ---
# --- fallback was removed: it silently overwrote correct Firestore-
# --- sourced content with years-stale data whenever this secret was
# --- missing, with no visible error. Fail loudly instead. ---
sa_json = os.environ.get('FIREBASE_SERVICE_ACCOUNT', '')

if not sa_json or not sa_json.strip():
    print("FATAL: FIREBASE_SERVICE_ACCOUNT secret is empty or not set.")
    print("Set it in: repo Settings -> Secrets and variables -> Actions -> Repository secrets.")
    print("Refusing to fall back to stale data; no files were changed.")
    exit(1)

import firebase_admin
from firebase_admin import credentials, firestore

with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
    f.write(sa_json)
    sa_path = f.name

cred = credentials.Certificate(sa_path)
firebase_admin.initialize_app(cred)
db = firestore.client()

try:
    # No server-side order_by: a compound sort on two fields needs a
    # Firestore composite index. Sort client-side instead, same as
    # index.html's fetchProducts() does.
    docs = db.collection('products').stream()
    rows = []
    for doc in docs:
        d = doc.to_dict()
        name = (d.get('name') or '').strip()
        if not name: continue
        is_resource = d.get('isResource') is True
        # One-time bootstrap: these two items are free downloadable
        # charts, not sellable products, but predate the isResource
        # field. Seed it once from their existing name prefix so the
        # field becomes the durable source of truth in Firestore --
        # nothing downstream keys off this name prefix again.
        if not is_resource and name.startswith('Useful Information -'):
            doc.reference.update({'isResource': True})
            is_resource = True
        rows.append({
            'name':         name,
            'category':     (d.get('category') or '').strip(),
            'desc':         (d.get('desc') or '').strip(),
            'images':       d.get('images') or [],
            'priceDisplay': fmt_price(d.get('priceDisplay')),
            'packSizes':    [{**ps, 'price': fmt_price(ps.get('price'))} for ps in (d.get('packSizes') or []) if ps.get('size')],
            'inStock':      d.get('inStock', True),
            'sortOrder':    d.get('sortOrder', 0) or 0,
            'minQty':       max(1, int(d.get('minQty') or 1)),
            'isResource':   is_resource,
            # The admin panel stamps updatedAt on every save; the sitemap uses it
            # so Google sees which pages really changed (not today, every sync).
            'updated':      (d['updatedAt'].date().isoformat() if hasattr(d.get('updatedAt'), 'date') else ''),
        })
    rows.sort(key=lambda p: (p['category'], p['sortOrder']))
    print(f"Loaded {len(rows)} products from Firestore.")
except Exception as e:
    print(f"Firestore error: {e}")
    exit(1)

# ── Shared page chrome (brand header/footer, no Tailwind dependency) ──
# Brand tokens: this Python string can't @import index.html's :root
# CSS custom properties (no build pipeline connects the two), so the
# hex values below (#131313 ink, #FFF200 yellow, #000000 dark,
# #F6F3EA surface) are a manually-synced mirror of the :root block
# in index.html's <style> tag. Two-typeface system: Archivo
# (display/headings) + Manrope (body) — keep in sync with
# index.html's tailwind.config fontFamily.
PAGE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Manrope', sans-serif; color: #131313; background: #F6F3EA; line-height: 1.6; }
a { color: inherit; text-decoration: none; }
.header { background: #000000; padding: 18px 20px; display: flex; align-items: center; gap: 12px; }
.header img { width: 36px; height: 36px; object-fit: contain; }
.header .brand { font-family: 'Archivo', sans-serif; font-weight: 700; color: #fff; font-size: 18px; }
.header .tag { color: #FFF200; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; display: block; }
.wrap { max-width: 760px; margin: 0 auto; padding: 24px 20px 60px; }
.crumb { font-size: 14px; color: #4B5563; margin-bottom: 18px; }
.crumb a:hover { color: #131313; text-decoration: underline; }
.wrap h1 { font-family: 'Archivo', sans-serif; font-weight: 800; font-stretch: 78%; text-wrap: balance; font-size: 32px; color: #131313; margin-bottom: 10px; line-height: 1.25; }
.price { font-family: 'Archivo', sans-serif; font-stretch: 78%; font-size: 26px; font-weight: 800; color: #131313; margin-bottom: 14px; }
.stock-in { display: inline-block; background: #fff; color: #131313; border: 1px solid #E7E3D8; border-radius: 999px; font-size: 14px; font-weight: 700; padding: 4px 12px; margin-bottom: 16px; }
.stock-out { display: inline-block; background: #fff; color: #B42318; border: 1px solid #B42318; border-radius: 999px; font-size: 14px; font-weight: 700; padding: 4px 12px; margin-bottom: 16px; }
.product-img { width: 100%; max-width: 380px; display: block; background: #fff; border: 1px solid #E7E3D8; border-radius: 8px; margin-bottom: 10px; }
#share-canvas { display: none; }
.pmin { font-weight: 600; opacity: .8; }
.charts { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; margin-bottom: 24px; }
.chart figcaption { font-family: 'Archivo', sans-serif; font-weight: 700; font-size: 15px; margin-bottom: 8px; }
.chart img { width: 100%; height: auto; display: block; border: 1px solid #E7E3D8; border-radius: 8px; margin-bottom: 10px; }
.chart .btn { width: 100%; justify-content: center; }
.vt { border-top: 1px solid #E7E3D8; padding-top: 22px; margin: 8px 0 30px; }
.vt h2 { font-family: 'Archivo', sans-serif; font-stretch: 78%; font-weight: 800; font-size: 26px; line-height: 1.15; margin-bottom: 14px; }
.vt-row { background: #fff; border: 1px solid #E7E3D8; border-radius: 8px; padding: 14px 16px; margin-bottom: 10px; }
.vt-row h3 { font-family: 'Archivo', sans-serif; font-stretch: 78%; font-weight: 800; font-size: 20px; margin-bottom: 6px; }
.vt-row h3 span { display: block; font-family: 'Manrope', sans-serif; font-stretch: 100%; font-weight: 400; font-size: 15px; color: #4B5563; }
.vt-row ul { list-style: none; font-size: 16px; line-height: 1.6; }
.vt-note { font-size: 14px; color: #4B5563; margin: 6px 0 18px; }
.vt-sub { font-size: 16px; color: #4B5563; margin: -4px 0 12px; line-height: 1.5; }
.vt-intro { font-size: 16px; color: #4B5563; margin: -6px 0 14px; }
.vt-row ul a { font-weight: 700; color: #131313; text-decoration: underline; text-underline-offset: 4px; }
.vt-ur { font-stretch: 100%; font-family: 'KT Nastaliq', 'Noto Nastaliq Urdu', serif; text-align: right; margin-top: 18px; }
.vt-ur h2 { font-stretch: 100%; font-family: 'KT Nastaliq', 'Noto Nastaliq Urdu', serif; font-weight: 400; font-size: 26px; line-height: 1.9; }
.vt-ur .vt-row h3 { font-stretch: 100%; font-family: 'KT Nastaliq', 'Noto Nastaliq Urdu', serif; font-weight: 400; font-size: 22px; line-height: 1.9; }
.vt-ur .vt-row h3 span, .vt-ur .vt-row ul, .vt-ur .vt-note, .vt-ur .vt-intro { font-family: 'KT Nastaliq', 'Noto Nastaliq Urdu', serif; font-size: 19px; line-height: 2.2; }
.vt-ur .vt-row h3 span, .vt-ur .vt-note, .vt-ur .vt-intro { color: #302E29; }
.vt-ur, .vt-ur * { letter-spacing: 0 !important; }
.vt-ur h2 { margin-bottom: 14px; } .vt-ur .vt-intro { margin-top: 0; } .vt-ur .vt-row h3 { margin-bottom: 4px; }
.vt-link { display: grid; grid-template-columns: 1fr auto; column-gap: 12px; align-items: center; background: #fff; border: 1px solid #E7E3D8; border-radius: 8px; padding: 12px 16px; margin: 0 0 18px; max-width: 460px; color: #131313; text-decoration: none; }
.vt-link:hover { border-color: #131313; }
.vt-link strong { font-weight: 700; font-size: 16px; }
.vt-link span { grid-column: 1; font-size: 14px; color: #4B5563; }
.vt-link b { grid-column: 2; grid-row: 1 / span 2; font-size: 20px; }
.thumbs { display: flex; gap: 8px; margin-bottom: 20px; flex-wrap: wrap; }
.thumbs img { width: 64px; height: 64px; object-fit: cover; background: #fff; border: 2px solid #E7E3D8; border-radius: 6px; cursor: pointer; transition: border-color 0.15s; }
.thumbs img:hover { border-color: #FFF200; }
.packs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
.packs span { background: #131313; color: #fff; font-size: 14px; font-weight: 700; padding: 8px 14px; border-radius: 6px; }
.desc { color: #374151; font-size: 15px; margin-bottom: 26px; white-space: pre-line; font-family: 'Manrope', sans-serif; }
.cta { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 40px; }
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 48px; padding: 0 20px; font-size: 16px; font-weight: 700; border-radius: 6px; border: 1px solid transparent; }
.btn-primary { background: #131313; color: #fff; }
.btn-primary:hover { background: #000000; }
.btn-wa { background: #15803D; color: #fff; }
.btn-wa:hover { background: #166534; }
.btn-outline { background: #fff; color: #131313; border: 1px solid #131313; }
.btn-outline:hover { background: #F6F3EA; }
.btn-loading { opacity: 0.6; pointer-events: none; }
.pagenav { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 18px; }
.pagenav .btn { min-height: 40px; padding: 0 14px; font-size: 14px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; margin: 24px 0 32px; }
.card { background: #fff; border: 1px solid #E7E3D8; border-radius: 8px; padding: 14px; display: block; }
.card:hover { border-color: #FFF200; }
.card img { width: 100%; aspect-ratio: 1; object-fit: cover; margin-bottom: 10px; background: #F6F3EA; }
.card h3 { font-family: 'Archivo', sans-serif; font-stretch: 78%; font-weight: 800; font-size: 17px; color: #131313; margin-bottom: 4px; line-height: 1.2; }
.card .cprice { font-family: 'Archivo', sans-serif; font-stretch: 78%; font-size: 16px; font-weight: 800; color: #131313; }
.footer { text-align: center; padding: 30px 20px 96px; color: #4B5563; font-size: 14px; }
.footer a { color: #131313; }
ul.smlist { list-style: none; margin: 8px 0 26px; }
ul.smlist li { padding: 8px 0; border-bottom: 1px solid #E7E3D8; font-size: 15px; }
ul.smlist li a:hover { color: #131313; }
h2.smcat a { font-family:'Archivo',sans-serif; font-size: 20px; color: #131313; }
@font-face { font-family: 'KT Nastaliq'; src: url('/assets/fonts/mehr-nastaliq-web-urdu.woff2') format('woff2'); font-display: swap; unicode-range: U+0600-06FF, U+0750-077F, U+FB50-FDFF, U+FE70-FEFF, U+200C-200F; }
.ur { font-family: 'KT Nastaliq', 'Noto Nastaliq Urdu', serif; font-size: 22px; line-height: 2.1; color: #302E29; text-align: right; margin: 6px 0 12px; }
.ur-line { display: inline-block; width: 100%; text-align: right; font-family: 'KT Nastaliq', 'Noto Nastaliq Urdu', serif; font-size: 18px; line-height: 2.1; color: #302E29; }
.related { border-top: 1px solid #E7E3D8; padding-top: 22px; margin-bottom: 30px; }
.related h2 { font-family: 'Archivo', sans-serif; font-stretch: 78%; font-weight: 800; font-size: 24px; color: #131313; margin-bottom: 12px; }
.rel-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
@media (min-width: 640px) { .rel-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
.rel-grid .card { padding: 10px; }
.rel-grid .card img { object-fit: contain; background: #fff; }
.rel-all { display: inline-block; margin-top: 14px; font-weight: 700; font-size: 14px; color: #131313; text-decoration: underline; text-underline-offset: 4px; }
"""

def page_head_common():
    return ('<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..100,800&family=Manrope:wght@400;700&display=swap" rel="stylesheet">'
            f'<style>{PAGE_CSS}</style>'
            '<script async src="https://www.googletagmanager.com/gtag/js?id=G-GZN53B9YMP"></script>'
            '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}'
            "gtag('js', new Date());gtag('config', 'G-GZN53B9YMP');</script>")

def header_html():
    return f'''<div class="header">
<a href="{BASE_URL}/" style="display:flex;align-items:center;gap:12px">
<img src="{BASE_URL}/images/KT_Logo_Icon.png" alt="Khyber Traders logo">
<span><span class="brand">Khyber Traders</span><span class="tag">Wholesale Veterinary Pharmacy &middot; Karachi</span></span>
</a>
</div>'''

def footer_html():
    return f'''<div class="footer">
<p>Khyber Traders &middot; Katchi Gali, Karachi &middot; <a href="tel:+923352999006">0335 2999006</a> &middot; <a href="tel:+923102999262">0310-2999262</a></p>
<p style="margin-top:6px"><a href="{BASE_URL}/">Home</a> &middot; <a href="{BASE_URL}/sitemap.html">Full Catalog</a> &middot; <a href="{BASE_URL}/policy.html">Returns &amp; Delivery Policy</a></p>
</div>'''

# ── Extra chrome for /s/ product pages only (category & sitemap pages ──
# ── are untouched): the cart/checkout widget shared with index.html   ──
# ── needs Firebase + Tailwind + Font Awesome, loaded only here.        ──
def product_page_extra_head():
    # Speed (product pages are where shared WhatsApp links land): nothing
    # here blocks the first paint. Firebase is preloaded and run at the end
    # of <body> (in the page template, just before cart.js); icons load async; the
    # cart widget's utility classes come from the site stylesheet compiled at
    # deploy (deploy.yml, tailwind.config.js scans this file), not the ~400 KB
    # Tailwind Play CDN compiler.
    return '''<link rel="preload" as="script" href="https://www.gstatic.com/firebasejs/10.12.0/firebase-app-compat.js">
<link rel="preload" as="script" href="https://www.gstatic.com/firebasejs/10.12.0/firebase-firestore-compat.js">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" media="print" onload="this.media='all'">
<noscript><link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css"></noscript>
<link rel="stylesheet" href="https://animalhealth.pk/assets/site.css">
<style>
#cart-drawer { transition: transform 0.3s ease; transform: translateX(100%); }
#cart-drawer.open { transform: translateX(0); }
#cart-items-list::-webkit-scrollbar { width: 5px; }
#cart-items-list::-webkit-scrollbar-track { background: #F6F3EA; border-radius: 3px; }
#cart-items-list::-webkit-scrollbar-thumb { background: #131313; border-radius: 3px; }
.line-clamp-2 { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; white-space: normal; }
.pack-btn { background: #fff; border: 1px solid #9CA3AF; border-radius: 6px; color: #131313; font-size: 15px; font-weight: 700; padding: 10px 14px; cursor: pointer; font-family: 'Manrope', sans-serif; }
.pack-btn.active { border: 2px solid #131313; background: #F6F3EA; color: #131313; padding: 9px 13px; }
</style>'''

def header_html_with_cart():
    return f'''<div class="header" style="justify-content:space-between">
<a href="{BASE_URL}/" style="display:flex;align-items:center;gap:12px">
<img src="{BASE_URL}/images/KT_Logo_Icon.png" alt="Khyber Traders logo">
<span><span class="brand">Khyber Traders</span><span class="tag">Wholesale Veterinary Pharmacy &middot; Karachi</span></span>
</a>
<button id="cart-btn" onclick="openCart()" aria-label="View order list" style="position:relative;background:none;border:none;color:#FFF200;font-size:20px;cursor:pointer;padding:6px">
<i class="fas fa-shopping-cart"></i>
<span id="cart-badge" class="hidden" style="position:absolute;top:-2px;right:-2px;background:#FFF200;color:#131313;font-size:12px;font-weight:700;border-radius:9999px;min-width:18px;height:18px;padding:0 3px;display:flex;align-items:center;justify-content:center;line-height:1"></span>
</button>
</div>'''

def cart_widget_html():
    return '''<div id="cart-toast" class="hidden fixed bottom-28 left-1/2 -translate-x-1/2 z-[300] bg-brand-dark text-white text-sm font-bold px-4 py-3 rounded-md shadow-xl pointer-events-none max-w-xs text-center"></div>
<div id="cart-overlay" class="hidden fixed inset-0 bg-black/60 z-[250]" onclick="closeCart()"></div>
<div id="cart-drawer" class="fixed top-0 right-0 h-full w-full max-w-sm bg-white z-[260] shadow-2xl flex flex-col"></div><!-- built by ensureCartShell() in assets/cart.js -->
<!-- Checkout screen: built by openCheckout() in assets/cart.js (shared with the homepage). -->
<div id="checkout-screen" class="hidden fixed inset-0 bg-[#F6F3EA] z-[280] flex flex-col" role="dialog" aria-modal="true" aria-label="Checkout"></div>'''

# ── Generate /s/ product pages and products.json ──
if not os.path.exists('s'):
    os.makedirs('s')

for f in os.listdir('s'):
    if f.endswith('.html'):
        os.remove(os.path.join('s', f))

products_data = []
by_category = {}

# "More in this category" on each product page: visitors arriving from a
# shared WhatsApp link see related products instead of a dead end.
# In-stock first, free downloads excluded, at most 4.
rows_by_cat = {}
for r in rows:
    if not r.get('isResource'):
        rows_by_cat.setdefault(r['category'], []).append(r)

def pack_min_html(ps):
    """' · min 6' after a pack size that has its own minimum order (Dec 2026)."""
    try:
        m = int(ps.get('minQty') or 0)
    except (TypeError, ValueError):
        m = 0
    return f'<small class="pmin"> · min {m}</small>' if m > 1 else ''

def related_html(p):
    others = rotated_related(rows_by_cat.get(p['category'], []), p['name'])
    if not others:
        return ''
    cards = []
    for r in others:
        packs = r.get('packSizes') or []
        if packs:
            price = f'{packs[0].get("size","")} {packs[0].get("price","")}{" +" if len(packs) > 1 else ""}'
        else:
            price = r.get('priceDisplay') or ''
        shown = H.escape(strip_emoji(r['name']))
        rimg = (r.get('images') or [f"{BASE_URL}/images/website%20banner.jpg"])[0]
        cards.append(f'<a class="card" href="{BASE_URL}/s/{get_clean_slug(r["name"])}.html">'
                     f'<img src="{cld_optimize(rimg, 300)}" alt="{shown}" loading="lazy">'
                     f'<h3>{shown}</h3>' + (f'<div class="cprice">{H.escape(price)}</div>' if price else '') + '</a>')
    cat_name = H.escape(cat_title(p['category']))
    total = len(rows_by_cat.get(p['category'], []))
    return (f'<section class="related"><h2>More in {cat_name}</h2><div class="rel-grid">{"".join(cards)}</div>'
            f'<a class="rel-all" href="{BASE_URL}/c/{get_clean_slug(p["category"])}.html">See all {total} in {cat_name} &rarr;</a></section>')

for p in rows:
    name  = p['name']
    # Display copies without emoji (brand rule). `name` itself stays as typed:
    # the slug, products.json and the embedded cart object key off it.
    disp  = strip_emoji(name)
    desc  = strip_emoji(p['desc'])
    imgs  = p['images']
    slug  = get_clean_slug(name)
    cat_slug = get_clean_slug(p['category'])
    if slug in PACK_PHOTOS:  # clean HD pack photo first, the existing pictures after it
        imgs = [f"{BASE_URL}/images/{PACK_PHOTOS[slug]}"] + [i for i in imgs if not i.endswith(PACK_PHOTOS[slug])]
    if slug in CHARTS:  # new bilingual charts replace the old single image
        imgs = [f"{BASE_URL}/images/charts/{CHARTS[slug][0]}-{lang}.jpg" for lang in ("english", "urdu")]
    img   = imgs[0] if imgs else f"{BASE_URL}/images/website%20banner.jpg"
    page_url = f"{BASE_URL}/s/{slug}.html"
    cat_link = f"{BASE_URL}/c/{cat_slug}.html"
    name_e = H.escape(disp)
    cat_e = H.escape(cat_title(p['category']))
    desc_line = desc.split(chr(10))[0].replace('*', '').strip() if desc else ''
    if desc_line.startswith('(') and desc_line.endswith(')'):
        desc_line = desc_line[1:-1].strip()
    if desc_line.lower() == disp.lower():
        desc_line = ''
    pack_sizes = p.get('packSizes') or []
    urdu = cat_urdu(p['category'])
    price_phrase = price_text(p['priceDisplay'], pack_sizes)
    short_desc = H.escape(seo_product_desc(disp, price_phrase, desc_line, urdu, p.get('isResource', False)))
    title_e = H.escape(seo_product_title(disp, p.get('isResource', False), p['category']))
    og_title_e = H.escape(f"{disp} — {price_phrase}" if price_phrase and not p.get('isResource', False) else disp)
    if get_clean_slug(name) in RESOURCE_SEO:
        _t, _d, h1_e, _sub = RESOURCE_SEO[get_clean_slug(name)]
        title_e, short_desc, og_title_e = H.escape(_t), H.escape(_d), H.escape(_t.split(' | ')[0])
        sub_html = f'<p class="vt-sub">{_sub}</p>'
    else:
        h1_e, sub_html = None, ''
    price_num = parse_price_num(p['priceDisplay'])
    availability = "https://schema.org/InStock" if p['inStock'] else "https://schema.org/OutOfStock"
    is_resource = p.get('isResource', False)

    ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": disp,
        "image": imgs if imgs else [img],
        "description": (desc.replace('*', '') if desc else short_desc)[:500],
        "sku": slug,
        "category": cat_title(p['category']),
        # No "brand": Khyber Traders is the seller, not the maker of these products.
    }
    if pack_sizes:
        offers = []
        for ps in pack_sizes:
            pn = parse_price_num(ps.get('price', ''))
            if not pn: continue
            offers.append({
                "@type": "Offer",
                "name": ps.get('size', ''),
                "url": page_url,
                "priceCurrency": "PKR",
                "price": pn.replace(',', ''),
                "itemCondition": "https://schema.org/NewCondition",
                "availability": availability,
                "seller": {"@type": "Organization", "name": "Khyber Traders"},
                "hasMerchantReturnPolicy": {
                    "@type": "MerchantReturnPolicy",
                    "applicableCountry": "PK",
                    "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
                    "merchantReturnDays": 7,
                    "returnPolicyUrl": f"{BASE_URL}/policy.html"
                }
            })
        if offers:
            ld["offers"] = offers
    elif price_num:
        ld["offers"] = {
            "@type": "Offer",
            "url": page_url,
            "priceCurrency": "PKR",
            "price": price_num.replace(',', ''),
            "itemCondition": "https://schema.org/NewCondition",
            "availability": availability,
            "seller": {"@type": "Organization", "name": "Khyber Traders"},
            "hasMerchantReturnPolicy": {
                "@type": "MerchantReturnPolicy",
                "applicableCountry": "PK",
                "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
                "merchantReturnDays": 7,
                "returnPolicyUrl": f"{BASE_URL}/policy.html"
            }
        }
    # Google's Product structured data requires offers, review, or
    # aggregateRating to be present -- a Product block with none of
    # those is invalid and gets flagged in Search Console. Around a
    # fifth of the catalog has no price set yet (out of stock /
    # not yet priced), so for those, skip the Product JSON-LD block
    # entirely rather than ship structured data Google will reject.
    # The breadcrumb JSON-LD below is unaffected and always emitted.
    if "offers" in ld:
        # Escape any literal "</" in the JSON payload (e.g. a product
        # name/desc containing "</script") so it can never prematurely
        # close this tag.
        ld_json_escaped = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')
        ld_json_script = f'<script type="application/ld+json">{ld_json_escaped}</script>'
    else:
        ld_json_script = ''

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": cat_title(p['category']), "item": cat_link},
            {"@type": "ListItem", "position": 3, "name": disp, "item": page_url},
        ]
    }
    breadcrumb_ld_json = json.dumps(breadcrumb_ld, ensure_ascii=False).replace('</', '<\\/')

    if len(pack_sizes) > 1:
        price_html = '<div class="packs" id="pack-selector">' + ''.join(
            f'<button type="button" class="pack-btn" data-idx="{i}" onclick="selectOrderPack({i})">{H.escape(ps.get("size",""))} — {H.escape(ps.get("price",""))}{pack_min_html(ps)}</button>'
            for i, ps in enumerate(pack_sizes)
        ) + '</div>'
    elif pack_sizes:
        price_html = '<div class="packs">' + ''.join(
            f'<span>{H.escape(ps.get("size",""))} — {H.escape(ps.get("price",""))}{pack_min_html(ps)}</span>' for ps in pack_sizes
        ) + '</div>'
    elif p['priceDisplay']:
        price_html = f'<div class="price">{H.escape(p["priceDisplay"])}</div>'
    else:
        price_html = ''
    stock_html = '' if is_resource else ('<span class="stock-in">In stock</span>' if p['inStock'] else '<span class="stock-out">Out of stock</span>')
    desc_html = wa_desc_html(desc) if desc else 'Contact us on WhatsApp for full product details.'
    alt_e = f"{name_e} — {cat_e} | Khyber Traders"
    thumbs_html = ''
    if len(imgs) > 1:
        thumbs_html = '<div class="thumbs">' + ''.join(
            f'<img src="{cld_optimize(im, 150)}" data-full="{cld_optimize(im, 700)}" alt="{alt_e}" loading="lazy" onclick="document.getElementById(\'main-img\').src=this.dataset.full">'
            for im in imgs
        ) + '</div>'

    # json.dumps() quotes with ", which would prematurely close this HTML
    # attribute's own " delimiters -- HTML-escape it so the quotes survive
    # as &quot; and the browser hands back a valid JS string/argument.
    name_js_attr = H.escape(json.dumps(name))
    category_js_attr = H.escape(json.dumps(p['category']))
    page_url_js_attr = H.escape(json.dumps(page_url))

    if is_resource:
        download_btn = '' if slug in CHARTS else f'<a class="btn btn-primary" href="{img}" download target="_blank"><i class="fas fa-download"></i> Download chart</a>'
        cta_html = (
            download_btn +
            f'<button type="button" class="btn btn-outline" onclick="shareProductNative(event,{name_js_attr})"><i class="fas fa-share-nodes"></i> Share</button>'
        )
    elif p['inStock']:
        # "Order via WhatsApp" used to bypass the cart/checkout flow
        # entirely with a bare single-item message -- no chance to add
        # more items, and no minimum-order/delivery-charge info. Checkout
        # Now now goes through the same cart + checkout screen as adding
        # multiple items does. Ask a Question stays a separate, instant,
        # no-form shortcut for a pre-order question.
        cta_html = (
            f'<button type="button" class="btn btn-primary" onclick="window.addToCart({name_js_attr}, window.__SELECTED_PACK__)"><i class="fas fa-plus"></i> Add to order</button>'
            f'<button type="button" class="btn btn-wa" onclick="window.checkoutProduct({name_js_attr}, window.__SELECTED_PACK__)"><i class="fab fa-whatsapp"></i> Order now on WhatsApp</button>'
            f'<button type="button" class="btn btn-outline" onclick="window.inquireProduct({name_js_attr},{category_js_attr},{page_url_js_attr})"><i class="fas fa-circle-question"></i> Ask a question</button>'
            f'<button type="button" class="btn btn-outline" onclick="shareProductNative(event,{name_js_attr})"><i class="fas fa-share-nodes"></i> Share</button>'
        )
    else:
        cta_html = (
            '<button type="button" class="btn btn-outline" style="opacity:.5;cursor:not-allowed" disabled>Out of stock</button>'
            f'<button type="button" class="btn btn-outline" onclick="window.inquireProduct({name_js_attr},{category_js_attr},{page_url_js_attr})"><i class="fas fa-circle-question"></i> Ask a question</button>'
            f'<button type="button" class="btn btn-outline" onclick="shareProductNative(event,{name_js_attr})"><i class="fas fa-share-nodes"></i> Share</button>'
        )

    # window.__PRODUCT__ lets the shared cart.js (also used by index.html)
    # add this single product to the order list, share it, or build an
    # inquiry message without fetching the whole catalog. Escape literal
    # "</" the same way as the JSON-LD above.
    product_json = json.dumps({
        "name":         name,
        "category":     p['category'],
        "desc":         desc,
        "packSizes":    pack_sizes,
        "priceDisplay": p['priceDisplay'],
        "images":       imgs,
        "inStock":      p['inStock'],
        "minQty":       p['minQty'],
        "isResource":   is_resource,
    }, ensure_ascii=False).replace('</', '<\\/')
    # Loaded after cart.js (below) so fetchSettings(), defined there, exists
    # by the time this script calls it.
    page_script = f"""<script>
    window.__PRODUCT__ = {product_json};
    window.__SELECTED_PACK__ = (window.__PRODUCT__.packSizes && window.__PRODUCT__.packSizes.length === 1) ? window.__PRODUCT__.packSizes[0] : null;  // several sizes: the customer picks one
    function selectOrderPack(idx) {{
        window.__SELECTED_PACK__ = window.__PRODUCT__.packSizes[idx];
        document.querySelectorAll('.pack-btn').forEach(function(btn, i) {{
            btn.classList.toggle('active', i === idx);
        }});
    }}
    fetchSettings();
    </script>"""

    file_content = f"""<!DOCTYPE html>
    <html lang="en">
    <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title_e}</title>
    <meta name="description" content="{short_desc}">
    <link rel="canonical" href="{page_url}">
    <meta property="og:title" content="{og_title_e}">
    <meta property="og:description" content="{short_desc}">
    <meta property="og:image" content="{cld_optimize(img, 1000)}">
    <meta property="og:url" content="{page_url}">
    <meta property="og:type" content="product">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{og_title_e}">
    <meta name="twitter:description" content="{short_desc}">
    <meta name="twitter:image" content="{cld_optimize(img, 1000)}">
    <link rel="icon" type="image/png" sizes="32x32" href="{BASE_URL}/images/favicon-32.png">
    <link rel="icon" type="image/png" sizes="64x64" href="{BASE_URL}/images/favicon-64.png">
    {ld_json_script}
    <script type="application/ld+json">{breadcrumb_ld_json}</script>
    {page_head_common()}
    {product_page_extra_head()}
    </head>
    <body>
    {header_html_with_cart()}
    <div class="wrap">
    <div class="pagenav">
    <a href="{BASE_URL}/" class="btn btn-outline"><i class="fas fa-home"></i> Home</a>
    <a href="{cat_link}" class="btn btn-outline"><i class="fas fa-arrow-left"></i> {cat_e}</a>
    </div>
    <div class="crumb"><a href="{BASE_URL}/">Home</a> &rsaquo; <a href="{cat_link}">{cat_e}</a> &rsaquo; {name_e}</div>
    {charts_html(slug, BASE_URL) or f'<img class="product-img" id="main-img" src="{cld_optimize(img, 700)}" alt="{alt_e}" loading="lazy">' + thumbs_html}
    <h1>{h1_e or name_e}</h1>
    {sub_html}
    {f'<p class="ur" lang="ur" dir="rtl">{H.escape(urdu)}</p>' if urdu else ''}
    {price_html}
    {stock_html}
    <p class="desc">{desc_html}</p>
    {schedule_link_html(p['category'], BASE_URL, slug)}
    <div class="cta">
    {cta_html}
    </div>
    {chart_text_html(slug)}
    {'' if p.get('isResource') else related_html(p)}
    </div>
    {footer_html()}
    {cart_widget_html()}
    <canvas id="share-canvas"></canvas>
    <script src="https://www.gstatic.com/firebasejs/10.12.0/firebase-app-compat.js"></script>
    <script src="https://www.gstatic.com/firebasejs/10.12.0/firebase-firestore-compat.js"></script>
    <script src="{BASE_URL}/assets/cart.js"></script>
    {page_script}
    </body>
    </html>"""

    with open(f"s/{slug}.html", "w", encoding="utf-8") as fh:
        fh.write(file_content)

    entry = {
        "category":     p['category'],
        "name":         name,
        "slug":         slug,
        "inStock":      p['inStock'],
        "priceDisplay": p['priceDisplay'],
        "images":       imgs,
        "packSizes":    pack_sizes,
    }
    # products.json keeps its original schema -- only images/packSizes are
    # used locally to build the /s/ and /c/ page HTML, not written out.
    products_data.append({k: v for k, v in entry.items() if k not in ("images", "packSizes")})
    by_category.setdefault(p['category'], []).append(entry)

with open("products.json", "w", encoding="utf-8") as jf:
    json.dump(products_data, jf, ensure_ascii=False, indent=2)

print(f"Generated {len(products_data)} product pages and products.json.")

# ── Generate category share cards (/c/{slug}.html + images/og/{slug}.png) ──
# Icon rules must mirror CAT_ICONS in index.html — keep both in sync when adding keywords.
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = "assets/fonts"
ICON_CODEPOINTS = {
    "pump-soap": "e06b", "cow": "f6c8", "bottle-droplet": "e4c4", "tags": "f02c",
    "wheat-awn": "e2cd", "prescription-bottle-medical": "f486", "dna": "f471",
    "filter": "f0b0", "calendar-days": "f073", "shield-virus": "e06c", "syringe": "f48e",
    "flask": "f0c3", "clipboard-list": "f46d", "box-open": "f49e", "glass-water": "e4f4",
    "screwdriver-wrench": "f7d9", "toolbox": "f552", "globe": "f0ac", "heart-pulse": "f21e",
}
# GOLD is the dominant field (matches the homepage tile cards), DARK is the
# icon circle / heading / border, MUTED is the de-emphasized subtitle line.
GOLD, DARK, MUTED = (255,242,0), (0,0,0), (60,60,60)
CARD_W, CARD_H = 1200, 630
STRIP_H = 116
BORDER = 22

def load_font(name, size, weight=None):
    f = ImageFont.truetype(f"{FONT_DIR}/{name}", size)
    if weight:
        try: f.set_variation_by_axes([weight])
        except Exception: pass
    return f

def center_text(draw, y, text, font, fill, tracking=0):
    if tracking:
        widths = [draw.textlength(ch, font=font) + tracking for ch in text]
        total = sum(widths) - tracking
        x = (CARD_W - total) / 2
        for ch, w in zip(text, widths):
            draw.text((x, y), ch, font=font, fill=fill); x += w
    else:
        tw = draw.textlength(text, font=font)
        draw.text(((CARD_W - tw) / 2, y), text, font=font, fill=fill)

def wrap_text(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def make_category_og_image(cat, slug):
    img = Image.new("RGB", (CARD_W, CARD_H), GOLD)
    dr = ImageDraw.Draw(img)
    dr.rectangle([0, CARD_H - STRIP_H, CARD_W, CARD_H], fill=DARK)
    dr.rectangle([BORDER, BORDER, CARD_W - BORDER - 1, CARD_H - BORDER - 1], outline=DARK, width=3)

    name = cat_title(cat)
    # Pick the biggest heading size (of a few steps) that still wraps to at
    # most 2 lines, so short names get to use the extra space instead of
    # leaving it empty, and long names scale down instead of overflowing.
    # Brand display face: Archivo ExtraBold narrowed to 78% (as on the site).
    for size in (96, 86, 76, 66):
        tf = ImageFont.truetype(f"{FONT_DIR}/Archivo-Variable.ttf", size)
        tf.set_variation_by_axes([800, 78])
        lines = wrap_text(dr, name, tf, 1040)
        if len(lines) <= 2:
            break

    icon_d = 148
    gap_icon_heading = 46
    line_gap = 14
    heading_h = len(lines) * tf.size + (len(lines) - 1) * line_gap
    gap_heading_divider = 40  # clears descenders (g/y/p) instead of touching them
    divider_h = 5
    gap_divider_subtitle = 26
    sub_font = load_font("Manrope.ttf", 26, 500)

    # Center the whole icon+heading+divider+subtitle block within the space
    # above the bottom strip, rather than pinning it to fixed y-positions.
    block_h = icon_d + gap_icon_heading + heading_h + gap_heading_divider + divider_h + gap_divider_subtitle + sub_font.size
    avail_h = (CARD_H - STRIP_H) - BORDER
    top = BORDER + (avail_h - block_h) / 2

    cy = top + icon_d / 2
    dr.ellipse([CARD_W/2 - icon_d/2, cy - icon_d/2, CARD_W/2 + icon_d/2, cy + icon_d/2], fill=DARK)
    glyph = chr(int(ICON_CODEPOINTS[icon_for(cat)], 16))
    gf = ImageFont.truetype(f"{FONT_DIR}/FontAwesomeSolid.ttf", int(icon_d * 0.44))
    bb = dr.textbbox((0, 0), glyph, font=gf)
    dr.text((CARD_W/2 - (bb[0]+bb[2])/2, cy - (bb[1]+bb[3])/2), glyph, font=gf, fill=GOLD)

    y = top + icon_d + gap_icon_heading
    for ln in lines:
        center_text(dr, y, ln, tf, DARK)
        y += tf.size + line_gap
    y = y - line_gap + gap_heading_divider
    dr.rectangle([CARD_W/2 - 55, y, CARD_W/2 + 55, y + divider_h], fill=DARK)
    y += divider_h + gap_divider_subtitle
    center_text(dr, y, "KHYBER TRADERS  ·  WHOLESALE VETERINARY PHARMACY", sub_font, MUTED, tracking=2)

    # URL row: small globe icon + bigger, bolder domain name, both centered
    # together as one unit in the bottom strip.
    url_font = load_font("Manrope.ttf", 50, 800)
    url_text = "animalhealth.pk"
    url_tb = dr.textbbox((0, 0), url_text, font=url_font)
    url_w, url_h = url_tb[2] - url_tb[0], url_tb[3] - url_tb[1]

    globe_font = ImageFont.truetype(f"{FONT_DIR}/FontAwesomeSolid.ttf", 38)
    globe_glyph = chr(int(ICON_CODEPOINTS["globe"], 16))
    globe_tb = dr.textbbox((0, 0), globe_glyph, font=globe_font)
    globe_w, globe_h = globe_tb[2] - globe_tb[0], globe_tb[3] - globe_tb[1]

    icon_text_gap = 18
    row_x = (CARD_W - (globe_w + icon_text_gap + url_w)) / 2
    strip_cy = CARD_H - STRIP_H / 2
    dr.text((row_x - globe_tb[0], strip_cy - globe_h/2 - globe_tb[1]), globe_glyph, font=globe_font, fill=GOLD)
    dr.text((row_x + globe_w + icon_text_gap - url_tb[0], strip_cy - url_h/2 - url_tb[1]), url_text, font=url_font, fill=GOLD)

    os.makedirs("images/og", exist_ok=True)
    img.save(f"images/og/{slug}.png", optimize=True)

# User-approved, hand-written intro paragraphs (not auto-generated from
# product data) giving each category page real, unique body content —
# Search Console flagged these pages as thin/near-duplicate. Keyed by the
# exact category string as stored in Firestore; a category not in this
# dict simply renders without an intro (no error).
CATEGORY_INTROS = {
    "anti-lice shampoo for cattle": "Specialized shampoos formulated for cattle to control lice and small external parasites while keeping the coat and skin clean and healthy. Available in small packs and bulk 5-litre cans for wholesale buyers.",
    "butter milk for fattening cattle": "Milk replacer powder (CMR) used as an easy-to-use, hygienic substitute or supplement to natural milk when raising and fattening calves, formulated for consistent milk/butter fat and high protein content.",
    "dewromer drenches": "Oral deworming drenches for cattle and goats, formulated with anthelmintic actives such as albendazole, oxfendazole, and levamisole to control internal parasites such as roundworms, lungworms, and liver fluke, as part of a regular herd deworming programme.",
    "drench guns and drencher syringes": "Application equipment for administering oral drenches accurately and efficiently, available in sizes suited to both goats and cattle.",
    "ear tags for cattle & goats": "Identification tags for cattle and goats, used for herd record-keeping, traceability, and management. Supplied in bulk with optional laser engraving.",
    "feed premix & minerals mixture": "Vitamin and mineral premix powders added to cattle feed to support general nutrition, growth, and condition, including combinations of vitamins, minerals, DCP, yeast, and toxin binders.",
    "gripe water": "A supportive product for digestive discomfort in young calves, goats, and fattening cattle, mixed with water and dosed according to animal size.",
    "ivomec & other skin inj.": "Injectable ivermectin-based products used for the control of internal and external parasites in cattle, buffalo, sheep, and goats, sourced from established manufacturers.",
    "calcium & vitamin supplements": "Calcium and multivitamin supplements for cows, buffaloes, sheep, goats and poultry.",
    "calving & fertility care": "Products for cows and buffaloes around calving and for fertility.",
    "liver tonic / growth promoter / digestive support": "Tonics formulated to support liver function, digestion, and overall growth in cattle as part of routine herd health management.",
    "protocol of artificial insemination (ai)": "A reference guide to artificial insemination protocols for cattle breeding programmes, including Ov-Synch scheduling, for farm and veterinary use.",
    "steel needles and reusable injectors for vet use": "Royal Caina original steel needles in 16G, 17G and 18G, 3/4 inch, for intramuscular injection (144 needles per gross), and durable reusable injectors in 3, 5, 10, 20, 30 and 50 ml, for vets and farms.",
    "toxin binders": "Feed additives formulated to bind mycotoxins that can occur in contaminated feed, intended to support animal health and feed safety as part of a herd nutrition programme.",
    "vaccine chart and dosage schedule": "A reference chart summarizing common cattle vaccination timing and dosage schedules, intended as a general guide for farm and veterinary planning.",
    "vaccines": "Vaccines for common cattle and small-ruminant diseases including FMD (Foot & Mouth Disease), LSD (Lumpy Skin Disease), PPR, HS/Pasteurella, and clostridial diseases, sourced from manufacturers in Russia, Turkey, and Spain.",
}

def make_category_page(cat, slug, products):
    cat_e = H.escape(cat_title(cat))
    page_url = f"{BASE_URL}/c/{slug}.html"
    # "#cat=" rather than "?cat=": the button still opens the catalogue on this
    # category, but Google doesn't treat a #-link as a separate page to index.
    interactive_link = f"{BASE_URL}/#cat={slug}"
    og_image = f"{BASE_URL}/images/og/{slug}.png"
    cat_ur = cat_urdu(cat)
    short_desc = H.escape(seo_category_desc(cat_title(cat), CATEGORY_INTROS.get(cat.strip().lower(), ''), len(products), cat_ur))
    cat_title_e = H.escape(seo_category_title(cat_title(cat), cat))

    ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": cat_title(cat),
        "url": page_url,
        "hasPart": [
            # WebPage, not Product: this is a lightweight link reference to
            # the product's own page, which already carries full Product
            # schema (offers/price/availability). Typing these as Product
            # without those fields tripped Google's Product rich-result
            # validator ("Either 'offers', 'review', or 'aggregateRating'
            # should be specified") on every single item, on every category
            # page.
            {"@type": "WebPage", "name": strip_emoji(p['name']), "url": f"{BASE_URL}/s/{p['slug']}.html"}
            for p in products
        ]
    }
    # Escape any literal "</" in the JSON payload (e.g. a product name/desc
    # containing "</script") so it can never prematurely close this tag.
    ld_json = json.dumps(ld, ensure_ascii=False).replace('</', '<\\/')

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": cat_title(cat), "item": page_url},
        ]
    }
    breadcrumb_ld_json = json.dumps(breadcrumb_ld, ensure_ascii=False).replace('</', '<\\/')

    cards = []
    for p in products:
        pimg = p['images'][0] if p['images'] else f"{BASE_URL}/images/website%20banner.jpg"
        p_packs = p.get('packSizes') or []
        if p_packs:
            lowest = p_packs[0]
            price_tag = f'<div class="cprice">{H.escape(lowest.get("size",""))} {H.escape(lowest.get("price",""))}{" +" if len(p_packs) > 1 else ""}</div>'
        elif p['priceDisplay']:
            price_tag = f'<div class="cprice">{H.escape(p["priceDisplay"])}</div>'
        else:
            price_tag = ''
        card_alt = f'{H.escape(strip_emoji(p["name"]))} — {cat_e} | Khyber Traders'
        cards.append(f'''<a class="card" href="{BASE_URL}/s/{p['slug']}.html">
    <img src="{cld_optimize(pimg, 450)}" alt="{card_alt}" loading="lazy">
    <h3>{H.escape(strip_emoji(p['name']))}</h3>
    {price_tag}
    </a>''')

    html_out = f"""<!DOCTYPE html>
    <html lang="en">
    <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{cat_title_e}</title>
    <meta name="description" content="{short_desc}">
    <link rel="canonical" href="{page_url}">
    <meta property="og:title" content="{cat_e} — Khyber Traders">
    <meta property="og:description" content="{short_desc}">
    <meta property="og:image" content="{og_image}">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta property="og:url" content="{page_url}">
    <meta property="og:type" content="website">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{cat_e} — Khyber Traders">
    <meta name="twitter:description" content="{short_desc}">
    <meta name="twitter:image" content="{og_image}">
    <link rel="icon" type="image/png" sizes="32x32" href="{BASE_URL}/images/favicon-32.png">
    <link rel="icon" type="image/png" sizes="64x64" href="{BASE_URL}/images/favicon-64.png">
    <script type="application/ld+json">{ld_json}</script>
    <script type="application/ld+json">{breadcrumb_ld_json}</script>
    {page_head_common()}
    </head>
    <body>
    {header_html()}
    <div class="wrap">
    <div class="crumb"><a href="{BASE_URL}/">Home</a> &rsaquo; {cat_e}</div>
    <h1>{cat_e}</h1>
    {f'<p class="ur" lang="ur" dir="rtl">{H.escape(cat_ur)}</p>' if cat_ur else ''}
    {f'<p class="desc">{H.escape(CATEGORY_INTROS[cat.strip().lower()])}</p>' if cat.strip().lower() in CATEGORY_INTROS else ''}
    <p class="desc" style="margin-bottom:6px">{len(products)} product{'s' if len(products) != 1 else ''} available for wholesale order.</p>
    {schedule_link_html(cat, BASE_URL)}
    <div class="cta"><a class="btn btn-primary" href="{interactive_link}">Open in the catalogue <i class="fas fa-arrow-right"></i></a></div>
    <div class="grid">
    {''.join(cards)}
    </div>
    </div>
    {footer_html()}
    </body>
    </html>"""
    os.makedirs("c", exist_ok=True)
    with open(f"c/{slug}.html", "w", encoding="utf-8") as fh:
        fh.write(html_out)

live_categories = sorted({p["category"] for p in rows if p["category"]})
live_slugs = set()
for cat in live_categories:
    slug = get_clean_slug(cat)
    live_slugs.add(slug)
    make_category_og_image(cat, slug)
    make_category_page(cat, slug, by_category.get(cat, []))

# Remove cards for categories that no longer exist (renamed/deleted)
for folder, ext in (("c", ".html"), ("images/og", ".png")):
    if not os.path.exists(folder): continue
    for fn in os.listdir(folder):
        if fn.endswith(ext) and fn[:-len(ext)] not in live_slugs:
            os.remove(os.path.join(folder, fn))

print(f"Generated {len(live_slugs)} category pages.")

# ── Redirect pages for old product URLs (not in the sitemap) ──
_live_slugs = {get_clean_slug(p['name']) for p in rows}
for _old, _new in REDIRECTS.items():
    if _new in _live_slugs and _old not in _live_slugs:
        with open(os.path.join('s', f'{_old}.html'), 'w', encoding='utf-8') as fh:
            fh.write(redirect_page_html(f"{BASE_URL}/s/{_new}.html"))

# ── Generate sitemap.xml and sitemap.html ──
sm_urls = [f"{BASE_URL}/", f"{BASE_URL}/policy.html"]
sm_urls += [f"{BASE_URL}/c/{get_clean_slug(c)}.html" for c in live_categories]
sm_urls += [f"{BASE_URL}/s/{get_clean_slug(p['name'])}.html" for p in rows]
# lastmod: when the page's products were last saved in the admin panel
# (omitted when unknown, rather than claiming "today" on every sync).
# Product photos are listed too, so they can appear in Google Images.
def _xml(s): return H.escape(s, quote=True)
_upd = {get_clean_slug(p['name']): max(p.get('updated', '') or '', CONTENT_UPDATED.get(get_clean_slug(p['name']), '')) for p in rows}
_cat_upd = {}
for p in rows:
    if p.get('updated'): _cat_upd[p['category']] = max(_cat_upd.get(p['category'], ''), p['updated'])
_site_upd = max([d for d in _upd.values() if d] + [CONTENT_UPDATED.get('', '')] or [''])
def _sm_url(loc, lastmod='', images=()):
    out = f'<url><loc>{_xml(loc)}</loc>' + (f'<lastmod>{lastmod}</lastmod>' if lastmod else '')
    out += ''.join(f'<image:image><image:loc>{_xml(i)}</image:loc></image:image>' for i in images if i and i.startswith('http'))
    return out + '</url>\n'
sm_items = _sm_url(f"{BASE_URL}/", _site_upd) + _sm_url(f"{BASE_URL}/policy.html")
sm_items += ''.join(_sm_url(f"{BASE_URL}/c/{get_clean_slug(c)}.html", _cat_upd.get(c, ''), [f"{BASE_URL}/images/og/{get_clean_slug(c)}.png"]) for c in live_categories)
for p in rows:
    s_ = get_clean_slug(p['name'])
    pimgs = ([f"{BASE_URL}/images/{PACK_PHOTOS[s_]}"] if s_ in PACK_PHOTOS else []) + list(p.get('images') or [])
    sm_items += _sm_url(f"{BASE_URL}/s/{s_}.html", _upd.get(s_, ''), list(dict.fromkeys(pimgs))[:5])
with open("sitemap.xml", "w", encoding="utf-8") as fh:
    fh.write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n{sm_items}</urlset>\n')

sm_sections = []
for cat in live_categories:
    cat_e = H.escape(cat_title(cat))
    cslug = get_clean_slug(cat)
    items = ''.join(f'<li><a href="{BASE_URL}/s/{p["slug"]}.html">{H.escape(strip_emoji(p["name"]))}</a></li>' for p in by_category.get(cat, []))
    sm_sections.append(f'<h2 class="smcat"><a href="{BASE_URL}/c/{cslug}.html">{cat_e}</a></h2><ul class="smlist">{items}</ul>')
sm_body = ''.join(sm_sections)
sitemap_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>All Veterinary Products &amp; Prices | Khyber Traders Karachi</title>
<meta name="description" content="Every wholesale veterinary product at Khyber Traders, Karachi, by category: vaccines, dewormers, injections, feed supplements, shampoos and farm equipment.">
<link rel="canonical" href="{BASE_URL}/sitemap.html">
<link rel="icon" type="image/png" sizes="32x32" href="{BASE_URL}/images/favicon-32.png">
<link rel="icon" type="image/png" sizes="64x64" href="{BASE_URL}/images/favicon-64.png">
{page_head_common()}
</head>
<body>
{header_html()}
<div class="wrap">
<div class="crumb"><a href="{BASE_URL}/">Home</a> &rsaquo; Full Catalog</div>
<h1>Full Product Catalog</h1>
{sm_body}
</div>
{footer_html()}
</body>
</html>"""
with open("sitemap.html", "w", encoding="utf-8") as fh:
    fh.write(sitemap_html)

print(f"Generated sitemap.xml ({len(sm_urls)} urls) and sitemap.html.")
