"""Pure, dependency-free helpers shared by the page generator and its tests.

Split out of generate_pages.py so these can be imported and unit-tested
without triggering that script's top-level Firestore fetch and file writes.
"""
import html
import re

def get_clean_slug(name):
    if not name: return ""
    name = name.lower()
    name = re.sub(r'&', 'and', name)
    name = re.sub(r'\s+', '-', name)
    name = re.sub(r'[^a-z0-9-]', '', name)
    return name

def parse_price_num(s):
    if not s: return None
    m = re.search(r'\d[\d,]*', s.replace(',', ''))
    return m.group(0) if m else None

def cat_title(cat):
    # Display only: the category is misspelt "dewromer" in Firestore; its URL
    # slug keeps that spelling so links don't break. Mirrors catTitle() in cart.js.
    return cat.title().replace('And', 'and').replace('For', 'for').replace(' Of ', ' of ').replace('Dewromer', 'Dewormer')

def truncate_meta(text, limit=157):
    # Truncate on the raw string before HTML-escaping (escaping can
    # expand length, e.g. " -> &quot;) and break at a word boundary
    # instead of mid-word, so search/social snippets never end on a
    # half-cut word.
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(' ', 1)[0].rstrip('.,;:—-')
    return cut + '…'

def cld_optimize(url, width):
    # Cloudinary-hosted product photos are served at whatever
    # resolution they were uploaded at, with no resize applied --
    # pages were shipping full-size originals just to paint small
    # thumbnails. Non-destructive: the original upload is untouched,
    # this only requests a resized/compressed on-the-fly derivative.
    # Non-Cloudinary images (plain files under /images/) pass
    # through unchanged since there's no transform service for them.
    if not url or 'res.cloudinary.com' not in url or '/upload/' not in url:
        return url
    return url.replace('/upload/', f'/upload/w_{width},q_auto,f_auto,c_limit/', 1)

def fmt_price(text):
    # Hand-typed prices ("Rs 500", "Rs. 10000", "Rs 80/-", "2000") in one
    # brand format, "Rs. 12,500". A plain price becomes that; an Rs amount
    # inside a longer note is formatted in place; anything else is left as
    # typed. Idempotent. Mirrors fmtPrice() in assets/cart.js.
    s = str(text or '').strip()
    group = lambda n: f"{int(n.replace(',', '')):,}"
    whole = re.match(r'^(?:Rs\.?|PKR)?\s*(\d{1,3}(?:,\d{3})+|\d+)\s*(?:/-)?$', s, re.I)
    if whole:
        return 'Rs. ' + group(whole.group(1))
    return re.sub(r'(?:Rs\.?|PKR)\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\s*/-)?', lambda m: 'Rs. ' + group(m.group(1)), s, flags=re.I)

_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]')

def strip_emoji(text):
    # Brand rule: no emoji in product text. Display only: names keep their
    # emoji as typed for slugs and cart keys. Keeps ©, ® and ™. Mirrors
    # stripEmoji() in assets/cart.js.
    lines = _EMOJI.sub('', str(text or '')).split('\n')
    return '\n'.join(re.sub(r'[ \t]{2,}', ' ', l).strip() for l in lines).strip()

def wa_desc_html(text):
    # Product descriptions are typed for WhatsApp, where *text* means bold.
    # Escape first, then turn *text* into <strong> and drop stray asterisks,
    # so pages don't show literal asterisks. Mirrors waDescHtml() in cart.js.
    escaped = html.escape(text or '')
    return re.sub(r'\*([^*\n]+)\*', r'<strong>\1</strong>', escaped).replace('*', '')

# Exact-match icon overrides, kept in sync with CATEGORY_ICON_OVERRIDES in
# index.html's homepage tile grid so a category's OG share thumbnail always
# shows the same icon as its tile. Checked before the keyword fallback below.
ICON_OVERRIDES = {
    'anti-lice shampoo for cattle': 'pump-soap',
    'butter milk for fattening cattle': 'glass-water',
    'dewromer drenches': 'bottle-droplet',
    'drench guns and drencher syringes': 'screwdriver-wrench',
    'ear tags for cattle & goats': 'tags',
    'feed premix & minerals mixture': 'wheat-awn',
    'gripe water': 'prescription-bottle-medical',
    'ivomec & other skin inj.': 'syringe',
    'liver tonic / growth promoter / digestive support': 'flask',
    'protocol of artificial insemination (ai)': 'dna',
    'steel needles and reusable injectors for vet use': 'toolbox',
    'toxin binders': 'filter',
    'vaccine chart and dosage schedule': 'calendar-days',
    'vaccines': 'shield-virus',
}
# Keyword fallback for any category not in the exact-match table above.
ICON_RULES = [
    ("shampoo", "pump-soap"), ("lice", "pump-soap"),
    ("milk", "glass-water"), ("fatten", "cow"),
    ("drench", "bottle-droplet"), ("dewormer", "bottle-droplet"), ("dewromer", "bottle-droplet"),
    ("tag", "tags"),
    ("feed", "wheat-awn"), ("premix", "wheat-awn"), ("mineral", "wheat-awn"),
    ("gripe", "prescription-bottle-medical"),
    ("insemination", "dna"),
    ("toxin", "filter"),
    ("chart", "calendar-days"), ("schedule", "calendar-days"),
    ("vaccine", "shield-virus"),
    ("inj", "syringe"), ("ivomec", "syringe"),
    ("liver", "flask"), ("tonic", "flask"), ("digestive", "flask"),
    ("protocol", "clipboard-list"),
]

def icon_for(cat):
    c = (cat or '').strip().lower()
    if c in ICON_OVERRIDES: return ICON_OVERRIDES[c]
    for kw, ic in ICON_RULES:
        if kw in c: return ic
    return "box-open"


# Bilingual chart files for the free "Useful Information" pages, keyed by
# page slug. Files live in images/charts/{key}-{english|urdu}.{webp,jpg,pdf}.
# Clean HD pack photos (owner, Dec 6 2026: "if clean and HD, add them alongside
# the current ones, best pictures first"). Real cut-outs from the reels studio
# (assets/products/*/pack_cutout*.png, long side >= 800 px) on white, 1000 px,
# in images/packs/. Shown before the existing pictures, which stay. Same map as
# PACK_PHOTOS in index.html (checked by test_js_python_parity.py).
PACK_PHOTOS = {
    'dilphes-hs-vaccine-100ml-spain-': 'packs/dilphes-hs-vaccine-100ml-spain-.jpg',
    'heavy-gold-5-in-1-powder-20kg': 'packs/heavy-gold-5-in-1-powder-20kg-studio.jpg',
    'ivermectin-sg-100ml': 'packs/ivermectin-sg-100ml.jpg',
    'ivomec-merialboehringer-brazil-500-ml': 'packs/ivomec-merialboehringer-brazil-500-ml.jpg',
    'power-v-mix-5kg': 'packs/power-v-mix-5kg.jpg',
    'life-gripe-water-1-and-5-litre': 'packs/life-gripe-water-1-and-5-litre.jpg',
    'heptasef-liver-tonic-1-and-5-litre': 'packs/heptasef-liver-tonic-1-and-5-litre.jpg',
    'buttery-milk-powder-cmr-26-28-milk-fat-with-34-protein': 'packs/buttery-milk-powder-cmr-26-28-milk-fat-with-34-protein.jpg',
}

CHARTS = {
    "useful-information---protocol-of-artificial-insemination-ai": (
        "ov-synch-chart",
        "OV Synch protocol chart for artificial insemination without heat detection: "
        "Day 0 beta-carotene with vitamin E and GnRH, Day 7 PG (prostaglandin), Day 9 GnRH, "
        "Day 10 A.I. within 12 to 20 hours, with brands and doses for cow, buffalo, sheep and goat"),
    "useful-information---cattle-vaccination-chart-and-dosage-schedule": (
        "vaccine-chart",
        "Vaccination chart for cattle and goats: FMD, HS, clostridial, LSD and PPR vaccines "
        "with doses, schedule, brands and how to store vaccines"),
    "useful-information-for-fattening-and-qurbani-animals": (
        "qurbani-basics-chart",
        "7 basics for Qurbani and fattening animals: deworming drenches, skin injection, "
        "mineral and vitamin premix, buttery milk, digestion and liver tonic, toxin binder "
        "and vaccines (FMD, HS, enterotoxemia, black quarter, lumpy skin, PPR), with brands"),
}

def charts_html(slug, base_url):
    """English + Urdu chart images with PDF downloads, or '' for other pages."""
    if slug not in CHARTS:
        return ""
    key, alt = CHARTS[slug]
    out = ['<div class="charts">']
    for lang, label in (("english", "English"), ("urdu", "Urdu &middot; اردو")):
        f = f"{base_url}/images/charts/{key}-{lang}"
        out.append(
            f'<figure class="chart"><figcaption>{label}</figcaption>'
            f'<a href="{f}.jpg" target="_blank"><picture><source srcset="{f}.webp" type="image/webp">'
            f'<img src="{f}.jpg" width="1080" height="1350" loading="lazy" '
            f'alt="{html.escape(alt)} ({lang.title()} version) | Khyber Traders, AnimalHealth.PK"></picture></a>'
            f'<a class="btn btn-primary" href="{f}.pdf" download><i class="fas fa-file-pdf"></i> Download {lang.title()} PDF</a>'
            '</figure>')
    out.append('</div>')
    return "".join(out)


# ── SEO (Dec 2026) ────────────────────────────────────────────────────
# Urdu names for each category, shown on category and product pages and
# used in their descriptions, so searches typed in Urdu can find them.
# Plain trade terms only, no claims. Categories not listed get no Urdu line.
CATEGORY_URDU = {
    'anti-lice shampoo for cattle': 'مویشیوں کے لیے جوئیں مار شیمپو',
    'butter milk for fattening cattle': 'جانوروں کے لیے دودھ کا پاؤڈر',
    'dewromer drenches': 'پیٹ کے کیڑوں کی دوا',
    'drench guns and drencher syringes': 'دوا پلانے والی ڈرینچ گن اور سرنج',
    'ear tags for cattle & goats': 'جانوروں کے کان کے ٹیگ',
    'feed premix & minerals mixture': 'ونڈا، منرل اور وٹامن مکسچر',
    'feeders and nipples': 'بچھڑوں کے فیڈر اور نپل',
    'gripe water': 'جانوروں کا گرائپ واٹر',
    'ivomec & other skin inj.': 'آئیوومیک اور دیگر انجیکشن',
    'liver tonic / growth promoter / digestive support': 'جگر کا ٹانک اور ہاضمے کی دوا',
    'steel needles and reusable injectors for vet use': 'جانوروں کی سوئیاں اور انجیکٹر',
    'toxin binders': 'ٹاکسن بائنڈر',
    'vaccines': 'جانوروں کی ویکسین',
}

def cat_urdu(cat):
    return CATEGORY_URDU.get((cat or '').strip().lower(), '')

def price_text(price_display, pack_sizes):
    """The price phrase for titles and descriptions: one price, or "from"
    the lowest pack price. '' when nothing has a number."""
    nums = []
    for ps in pack_sizes or []:
        n = parse_price_num(ps.get('price', ''))
        if n: nums.append(int(n.replace(',', '')))
    if nums:
        lo = min(nums)
        return (f"from Rs. {lo:,}" if len(set(nums)) > 1 else f"Rs. {lo:,}")
    n = parse_price_num(price_display or '')
    return f"Rs. {int(n.replace(',', '')):,}" if n else ''

# Search Console (Sep-Dec 2026): 67% of query impressions were "<thing>
# price in pakistan", and people name the product TYPE ("ivermectin
# injection", "mineral mixture", "ppr vaccine"), which our category names
# ("ivomec & other skin inj.", "feed premix & minerals mixture") and many
# product names don't say. These put the searchers' own words in the titles.
CATEGORY_SEO_TITLE = {
    'vaccines': 'PPR, Lumpy Skin (LSD) & FMD Vaccine Price in Pakistan',
    'ivomec & other skin inj.': 'Ivermectin & Ivomec Injection Price in Pakistan',
    'feed premix & minerals mixture': 'Mineral Mixture & Feed Premix Price in Pakistan',
    'toxin binders': 'Toxin Binder Price in Pakistan',
    'dewromer drenches': 'Dewormer Drench (Deworming Medicine) Price in Pakistan',
    'butter milk for fattening cattle': 'Calf Milk Replacer (Buttery Milk) Price in Pakistan',
    'liver tonic / growth promoter / digestive support': 'Liver Tonic & Growth Promoter Price in Pakistan',
}
# Added to a product's title when its name doesn't already contain it.
CATEGORY_PRODUCT_WORD = {
    'vaccines': 'Vaccine',
    'ivomec & other skin inj.': 'Injection',
    'feed premix & minerals mixture': 'Mineral Mixture',
    'toxin binders': 'Toxin Binder',
    'dewromer drenches': 'Dewormer',
    'liver tonic / growth promoter / digestive support': 'Liver Tonic',
}

def seo_product_title(name, is_resource=False, category=''):
    # Pakistanis search "<product> price in Pakistan"; lead with that.
    if is_resource:
        return f"{name} | Free Download | Khyber Traders"
    word = CATEGORY_PRODUCT_WORD.get((category or '').strip().lower(), '')
    if word and word.lower() not in name.lower() and not (word == 'Dewormer' and 'drench' in name.lower()):
        name = f"{name} {word}"
    return f"{name} Price in Pakistan | Khyber Traders"

def seo_product_desc(name, price, desc_line, urdu='', is_resource=False):
    if is_resource:
        text = f"{name}: free download from Khyber Traders, Karachi."
    else:
        text = f"{name}" + (f" wholesale price {price}." if price else " at wholesale price.")
        if urdu: text += f" {urdu}."
        text += " Order on WhatsApp from Khyber Traders, Karachi."
        if desc_line: text += f" {desc_line}."
        return truncate_meta(text)
    if urdu: text += f" {urdu}"
    return truncate_meta(text)

def seo_category_title(cat_name, category=''):
    custom = CATEGORY_SEO_TITLE.get((category or '').strip().lower())
    return f"{custom} | Khyber Traders" if custom else f"{cat_name}: Wholesale Price in Pakistan | Khyber Traders"

def seo_category_desc(cat_name, intro, count, urdu=''):
    lead = intro or f"Wholesale {cat_name.lower()} for livestock farms."
    text = f"{count} products" + (f" ({urdu})" if urdu else "") + f". {lead}"
    return truncate_meta(text)
