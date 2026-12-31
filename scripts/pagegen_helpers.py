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
    out = re.sub(r'\*([^*\n]+)\*', r'<strong>\1</strong>', escaped).replace('*', '')
    # Lines written in Urdu (Urdu script, no English letters) read right to
    # left in the Nastaliq font instead of running left to right.
    return '\n'.join(f'<span class="ur-line" lang="ur" dir="rtl">{l}</span>'
                     if re.search(r'[\u0600-\u06FF]', l) and not re.search(r'[A-Za-z]', re.sub(r'<[^>]+>', '', l)) else l
                     for l in out.split('\n'))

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
    'calcium & vitamin supplements': 'bottle-droplet',
    'calving & fertility care': 'heart-pulse',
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
    'calsol-d-1-litre-vetsol': 'packs/calsol-d-1-litre-vetsol.jpg',
    'alphacal-d-milk-booster-liquid': 'packs/alphacal-d-milk-booster-liquid.jpg',
    'growvite-plus-univet-ireland': 'packs/growvite-plus-univet-ireland.jpg',
    'heptasef-liver-tonic-1-and-5-litre': 'packs/heptasef-liver-tonic-1-and-5-litre.jpg',
    'buttery-milk-powder-cmr-26-28-milk-fat-with-34-protein': 'packs/buttery-milk-powder-cmr-26-28-milk-fat-with-34-protein.jpg',
    'utrosan-liquid-1-litre': 'packs/utrosan-liquid-1-litre.jpg',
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
    'calcium & vitamin supplements': 'کیلشیم اور وٹامن',
    'calving & fertility care': 'بیانے اور گابھن کی دیکھ بھال',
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
    'calcium & vitamin supplements': 'Calcium Supplement for Cows & Buffaloes Price in Pakistan',
    'calving & fertility care': 'Calving & Fertility Care for Cows & Buffaloes Price in Pakistan',
}
# Added to a product's title when its name doesn't already contain it.
CATEGORY_PRODUCT_WORD = {
    'vaccines': 'Vaccine',
    'ivomec & other skin inj.': 'Injection',
    'feed premix & minerals mixture': 'Mineral Mixture',
    'toxin binders': 'Toxin Binder',
    'dewromer drenches': 'Dewormer',
    'liver tonic / growth promoter / digestive support': 'Liver Tonic',
    'calcium & vitamin supplements': 'Supplement',
}

# Per-product word when the category word would be wrong for it.
PRODUCT_WORD = {
    'calsol-d-1-litre-vetsol': 'Calcium Liquid',
    'alphacal-d-milk-booster-liquid': 'Calcium',
    'growvite-plus-univet-ireland': 'Multivitamin',
}

def seo_product_title(name, is_resource=False, category=''):
    # Pakistanis search "<product> price in Pakistan"; lead with that.
    if is_resource:
        return f"{name} | Free Download | Khyber Traders"
    word = PRODUCT_WORD.get(get_clean_slug(name)) or CATEGORY_PRODUCT_WORD.get((category or '').strip().lower(), '')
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


# ── Chart text (Dec 2026) ────────────────────────────────────────────
# The vaccine chart page was a picture with ~96 words Google could read,
# so it ranked around position 36 for "vaccination schedule" searches. The
# same facts as text, copied from the owner's English and Urdu charts
# (images/charts/vaccine-chart-*.jpg) and nothing more: the chart gives no
# PPR repeat interval, so neither does this.
VACCINE_CHART_SLUG = "useful-information---cattle-vaccination-chart-and-dosage-schedule"
VACCINE_SCHEDULE = [
    # (disease, what it is, cow & buffalo, sheep & goat, when, extra, brands,
    #  urdu disease, urdu what, urdu dose line, urdu when)
    ("FMD", "Foot &amp; mouth disease", "2 ml", "1 ml", "Twice a year", "",
     "Arriah FMD (Russia, 50 ml), Aftodoll Jel (Turkey, 50 ml)",
     "منہ کھر", "ایف ایم ڈی", "گائے، بھینس: 2ml · بھیڑ، بکری: 1ml", "سال میں دو بار"),
    ("HS", "Haemorrhagic septicaemia", "2 ml", "1 ml", "Every 6 to 12 months", "",
     "Dilphes HS (Spain, 100 ml)",
     "گل گھوٹو", "ایچ ایس", "گائے، بھینس: 2ml · بھیڑ، بکری: 1ml", "ہر 6 سے 12 ماہ بعد"),
    ("Clostridial", "For several diseases like ETV (enterotoxemia), black quarter, sudden death and red water",
     "4 to 5 ml (depends on brand)", "2 ml", "2nd dose after 28 days, then twice a year", "",
     "Antox 9 (Russia, 100 ml), Cubolac 7 (Spain, 250 ml)",
     "کلوسٹریڈیل", "ای ٹی وی، چوڑے مار، اچانک موت، ریڈ واٹر جیسی کئی بیماریوں کے لیے",
     "گائے، بھینس: 4 سے 5ml، برانڈ کے مطابق · بھیڑ، بکری: 2ml", "28 دن بعد دوسری خوراک، پھر سال میں دو بار"),
    ("LSD", "Lumpy skin disease", "2 ml (cow)", "", "Once a year", "use within 2 hours",
     "LSD-NDoll (Turkey, 10 doses)",
     "لمپی سکن", "ایل ایس ڈی", "گائے: 2ml", "سال میں ایک بار، ملانے کے 2 گھنٹے میں لگائیں"),
    ("PPR", "For goats only", "", "1 ml (goat)", "", "use within 2 hours",
     "Pest Doll-S (Turkey, 100 doses), Arriah PPR (Russia, 50 doses)",
     "پی پی آر", "صرف بکریوں کے لیے", "بکری: 1ml", "ملانے کے 2 گھنٹے میں لگائیں"),
]
VACCINE_STORAGE_EN = ["Fridge, 2 to 8 °C. Never in the freezer.", "Keep in the dark, away from sunlight.",
                      "Shake liquid vaccines well before use.", "Opened liquid vial: use within 6 to 8 hours."]
VACCINE_STORAGE_UR = ["فریج میں رکھیں، 2 سے 8 ڈگری پر، فریزر میں نہیں۔", "اندھیرے میں رکھیں، دھوپ سے بچائیں۔",
                      "مائع ویکسین لگانے سے پہلے خوب ہلائیں۔", "کھلی مائع شیشی 6 سے 8 گھنٹے میں ختم کریں۔"]

def chart_text_html(slug):
    """The chart's content as readable text (English, then Urdu), or ''."""
    if slug in CHART_BLOCKS:
        return _blocks_html(CHART_BLOCKS[slug])
    if slug != VACCINE_CHART_SLUG:
        return ""
    en = []
    for d, what, big, small, when, extra, brands, *_ in VACCINE_SCHEDULE:
        rows = []
        if big: rows.append(f"<li><strong>Cow &amp; buffalo:</strong> {big}</li>")
        if small: rows.append(f"<li><strong>Sheep &amp; goat:</strong> {small}</li>")
        if when: rows.append(f"<li><strong>When:</strong> {when}</li>")
        if extra: rows.append(f"<li><strong>After mixing:</strong> {extra}</li>")
        rows.append(f"<li><strong>Brands:</strong> {brands}</li>")
        en.append(f'<div class="vt-row"><h3>{d} vaccine schedule <span>{what}</span></h3><ul>{"".join(rows)}</ul></div>')
    ur = "".join(f'<div class="vt-row"><h3>{u_d} <span>{u_what}</span></h3><ul>{"".join(f"<li>{x}</li>" for x in u_dose.split(" · "))}<li>{u_when}</li></ul></div>'
                 for *_, u_d, u_what, u_dose, u_when in VACCINE_SCHEDULE)
    return ('<section class="vt"><h2>Vaccination schedule for cattle, buffalo, sheep and goats</h2>'
            + "".join(en)
            + '<div class="vt-row"><h3>How to store vaccines <span>Cold chain</span></h3><ul>'
            + "".join(f"<li>{s}</li>" for s in VACCINE_STORAGE_EN) + '</ul></div>'
            + '<p class="vt-note">Vaccinate on your vet&#39;s advice. Vaccines are supplied in Karachi only (cold chain).</p>'
            + '<div class="vt-ur" lang="ur" dir="rtl"><h2>مویشیوں اور بکریوں کا ویکسین چارٹ</h2>' + ur
            + '<div class="vt-row"><h3>ویکسین کیسے رکھیں</h3><ul>' + "".join(f"<li>{s}</li>" for s in VACCINE_STORAGE_UR) + '</ul></div>'
            + '<p class="vt-note">ویکسین ڈاکٹر کے مشورے سے لگوائیں۔ ویکسین صرف کراچی میں دستیاب۔</p></div></section>')

AI_CHART_SLUG = "useful-information---protocol-of-artificial-insemination-ai"
FATTENING_CHART_SLUG = "useful-information-for-fattening-and-qurbani-animals"

# The other charts as text, same rule: only what the owner's chart says.
# Each: English h2, intro, rows (heading, sub line, list items), note; then
# the Urdu version. Brand names stay in the English half only, so no line
# mixes Urdu and English.
CHART_BLOCKS = {
    AI_CHART_SLUG: {
        "h2": "OV Synch (Ovsynch) protocol: insemination without heat (estrus) detection",
        "intro": "Heat synchronization for artificial insemination (A.I.) in cow, buffalo, sheep and goat.",
        "rows": [
            ("Day 0: β-Carotene + Vitamin E, then GnRH", "Same day", [
                "<strong>β-Carotene + Vit. E:</strong> 3.5 to 7 ml per 100 kg body weight",
                "<strong>Brand:</strong> Dalmavital (Italy)",
                "<strong>GnRH, same day:</strong> cow &amp; buffalo 2 ml (Conceptal 2.5 ml), sheep &amp; goat 1 ml",
                "<strong>GnRH brands:</strong> Dalmarelin (Italy, lecirelin), Conceptal (Star Laboratories, Pakistan, buserelin), Gonavet Veyx (Germany, gonadorelin)"]),
            ("Day 7: PG (prostaglandin)", "7 days later", [
                "<strong>Dose:</strong> cow &amp; buffalo 2 ml, sheep &amp; goat 1 ml",
                "<strong>Brands:</strong> Dalmazin (Italy, D-cloprostenol), PGF Veyx (Germany, cloprostenol), Cyclomate (Star Laboratories, Pakistan, cloprostenol), Fertagyl (Mylab, Pakistan, cloprostenol)"]),
            ("Day 9: GnRH", "2 days later", [
                "<strong>Dose:</strong> cow &amp; buffalo 2 ml (Conceptal 2.5 ml), sheep &amp; goat 1 ml",
                "<strong>Brands:</strong> same as Day 0"]),
            ("Day 10: Perform A.I.", "12 to 20 hours later", [
                "<strong>When:</strong> within 12 to 20 hours after the Day 9 injection"]),
        ],
        "note": "For information only. Consult a veterinary doctor before use.",
        "ur": {
            "h2": "اووسنک پروٹوکول: ہیٹ (ایسٹرس) معلوم کیے بغیر تخم ریزی",
            "intro": "مصنوعی تخم ریزی (اے آئی) کے لیے: گائے، بھینس، بھیڑ، بکری",
            "rows": [
                ("دن 0: بیٹا کیروٹین + وٹامن ای", "پھر، اسی دن جی این آر ایچ", [
                    "بیٹا کیروٹین + وٹامن ای: 3.5 سے 7 ملی لیٹر فی 100 کلو وزن",
                    "جی این آر ایچ: گائے / بھینس 2 ملی لیٹر (کانسیپٹل 2.5 ملی لیٹر)",
                    "بھیڑ / بکری 1 ملی لیٹر"]),
                ("دن 7: پی جی (پراسٹاگلینڈن)", "7 دن بعد", [
                    "گائے / بھینس 2 ملی لیٹر", "بھیڑ / بکری 1 ملی لیٹر"]),
                ("دن 9: جی این آر ایچ", "2 دن بعد", [
                    "گائے / بھینس 2 ملی لیٹر (کانسیپٹل 2.5 ملی لیٹر)", "بھیڑ / بکری 1 ملی لیٹر", "دن 0 والے برانڈ"]),
                ("دن 10: تخم ریزی (اے آئی) کریں", "12 سے 20 گھنٹے بعد", [
                    "دن 9 کے انجکشن کے 12 سے 20 گھنٹے کے اندر"]),
            ],
            "note": "نوٹ: صرف معلومات کے لیے۔ استعمال سے پہلے ویٹرنری ڈاکٹر سے مشورہ کریں۔",
        },
    },
    FATTENING_CHART_SLUG: {
        "h2": "7 basics for Qurbani and fattening animals",
        "intro": "Your Qurbani animal eats a lot… but doesn&#39;t gain weight? Check these seven basics.",
        "rows": [
            ("1. Deworming", "Medicine for worms in the stomach, liver, lungs and intestines", [
                "<strong>Effective drenches:</strong> NilzTong Drench (China), Cloxa Gold Drench (Pakistan), Tramazol (Albendazole) (Ireland), Atrizole Drench (Pakistan), Thunder Drench (Pakistan), Trifas Liquid (Pakistan)"]),
            ("2. Skin injection", "For ticks on the skin and hair diseases", [
                "<strong>Brands:</strong> any good company, such as Ivermectin (SG) (China), Ecomectin (UK), Unimec Plus (Hilton Pharma, Pakistan)"]),
            ("3. Mineral + vitamin premix", "Strength powder to mix in ration and fodder", [
                "<strong>Brands:</strong> Heavy Gold 5 in 1 (20 kg), Mega V Mix (Turkey, 20 kg), Power V Mix (5 kg)"]),
            ("4. Buttery milk", "Full cream milk for weight gain and a shining coat", [
                "<strong>Contains:</strong> 26–28% milk fat, 34% protein; 1 kg makes 10 L milk; 20 kg bag", "<strong>For:</strong> calves, goats and sheep"]),
            ("5. Digestion and liver tonic", "Growth promoter that helps digest fodder and corrects liver function", [
                "<strong>Brands:</strong> Hepta-Sef Liver Tonic Syrup, Life Gripe Water"]),
            ("6. Toxin binder", "Clay based and yeast based. Binds toxins in fodder and protects against zehr-baad and stomach diseases", [
                "<strong>Brands:</strong> Novasil Plus (BASF, USA), Mega-Tox Plus (Turkey), Mega-Tox Plain (Turkey)"]),
            ("7. All vaccines", "Most important. Imported, cold chain maintained", [
                "<strong>Vaccines:</strong> FMD, HS, enterotoxemia, black quarter, lumpy skin, PPR",
                f'<a href="/s/{VACCINE_CHART_SLUG}.html">See the vaccination schedule &rarr;</a>']),
        ],
        "note": "General information only. Ask your veterinary doctor about dose and timing.",
        "ur": {
            "h2": "قربانی اور گوشت والے جانوروں کا وزن بڑھانے کے لیے 7 بنیادی چیزیں",
            "intro": "قربانی کا جانور کھاتا تو بہت ہے… لیکن بنتا نہیں؟",
            "rows": [
                ("پیٹ کے کیڑوں کی دوائی", "", ["پیٹ، جگر، معدے، پھیپھڑوں اور آنتوں کے کیڑوں کے لیے"]),
                ("اسکن والا انجکشن", "", ["چمڑے میں لگی چیچڑیوں اور بالوں کی بیماریوں کے لیے"]),
                ("طاقت کا پاؤڈر", "منرل اور وٹامن پری مکس", ["راشن اور چارے میں مکس کرنے والا طاقت کا پاؤڈر"]),
                ("بٹری ملک", "", ["وزن بڑھانے اور کھال میں چمک لانے کے لیے فُل کریم دودھ", "بچھڑوں، بکروں اور بھیڑوں کے لیے"]),
                ("ہاضمے اور جگر کا ٹانک", "گروتھ پروموٹر", ["چارے کو ہضم کروانے اور جگر کے فعل کو درست کرنے کے لیے"]),
                ("ٹاکسن بائنڈر", "مٹی والا اور ییسٹ والا", ["چارے کا زہریلا مواد باندھ کر زہر باد اور پیٹ کی بیماریوں سے بچاتا ہے"]),
                ("ساری ویکسین", "سب سے ضروری", ["امپورٹڈ، کولڈ چین میں محفوظ", "منہ کھر، گل گھوٹو، انٹیروٹوکسیمیا، چوڑے مار، لمپی سکن، پی پی آر"]),
            ],
            "note": "یہ عمومی معلومات ہیں؛ مقدار اور وقت اپنے ویٹرنری ڈاکٹر سے پوچھیں۔",
        },
    },
}


def _block_rows(rows):
    out = []
    for h3, sub, items in rows:
        span = f" <span>{sub}</span>" if sub else ""
        out.append(f'<div class="vt-row"><h3>{h3}{span}</h3><ul>'
                   + "".join(f"<li>{x}</li>" for x in items) + "</ul></div>")
    return "".join(out)


def _blocks_html(b):
    u = b["ur"]
    return ('<section class="vt">'
            f'<h2>{b["h2"]}</h2><p class="vt-intro">{b["intro"]}</p>' + _block_rows(b["rows"])
            + f'<p class="vt-note">{b["note"]}</p>'
            + f'<div class="vt-ur" lang="ur" dir="rtl"><h2>{u["h2"]}</h2><p class="vt-intro">{u["intro"]}</p>'
            + _block_rows(u["rows"]) + f'<p class="vt-note">{u["note"]}</p></div></section>')


# Title / description for chart pages, in the words people search.
RESOURCE_SEO = {
    # slug: (<title>, meta description, visible H1, small line under the H1).
    # The H1 stays short and clean; search words go in the line under it,
    # the description and the chart text, so the page reads well to people.
    VACCINE_CHART_SLUG: (
        "Cattle & Goat Vaccination Chart: FMD, HS, LSD, PPR Schedule | Khyber Traders",
        "Vaccine schedule for cows, buffaloes, sheep and goats: FMD, HS, clostridial (ETV), "
        "LSD and PPR. Dose, how often, brands and storage. English and Urdu chart.",
        "Cattle &amp; Goat Vaccination Chart",
        "FMD, HS, LSD, PPR and ETV vaccine schedule with doses and brands, in English and Urdu"),
    AI_CHART_SLUG: (
        "OV Synch Protocol for A.I.: Heat Synchronization Chart | Khyber Traders",
        "Ovsynch protocol for cow, buffalo, sheep and goat: Day 0 GnRH, Day 7 PG, Day 9 GnRH, "
        "A.I. 12 to 20 hours later. Doses and brands. English and Urdu chart.",
        "OV Synch Protocol for A.I.",
        "Heat synchronization (Ovsynch) for cow, buffalo, sheep and goat: day-by-day doses and brands"),
    FATTENING_CHART_SLUG: (
        "7 Basics for Qurbani & Fattening Animals (Weight Gain) | Khyber Traders",
        "Qurbani animal eats a lot but doesn't gain weight? Deworming, skin injection, mineral premix, "
        "buttery milk, liver tonic, toxin binder and vaccines. English and Urdu.",
        "7 Basics for Qurbani &amp; Fattening Animals",
        "When your animal eats a lot but doesn&#39;t gain weight: what to check, with brands"),
}

FATTENING_LINK_CATEGORIES = {
    "dewromer drenches", "ivomec & other skin inj.", "feed premix & minerals mixture",
    "butter milk for fattening cattle", "liver tonic / growth promoter / digestive support",
    "gripe water", "toxin binders",
}


def schedule_link_html(category, base_url, slug=None):
    """A link from product/category pages to the matching chart page, or ''."""
    cat = (category or '').strip().lower()
    if cat == 'vaccines':
        target, title, text = VACCINE_CHART_SLUG, 'Vaccination schedule', 'FMD, HS, LSD and PPR: doses and when to give them'
    elif cat in FATTENING_LINK_CATEGORIES:
        target, title, text = FATTENING_CHART_SLUG, 'Animal not gaining weight?', '7 basics for Qurbani and fattening animals'
    else:
        return ""
    if target == slug:
        return ""
    return (f'<a class="vt-link" href="{base_url}/s/{target}.html">'
            f'<strong>{title}</strong><span>{text}</span><b aria-hidden="true">&rarr;</b></a>')


# ── Old product URLs that Google still knows (Dec 2026) ─────────────
# GitHub Pages can't send a 301, so each old slug gets a tiny page with a
# canonical tag and an instant refresh to the new one. Only clear renames
# (checked in git history); anything unclear stays a 404.
REDIRECTS = {
    # renamed 8 Oct 2026; the old page's text was "DILPHES HS VACCINE SPAIN 100ML"
    "hs-and-pasturella-vaccine": "dilphes-hs-vaccine-100ml-spain-",
    # renamed 3 Jul 2026 (CMR added to the name)
    "buttery-milk-powder-26-28-milk-fat-with-34-protein": "buttery-milk-powder-cmr-26-28-milk-fat-with-34-protein",
    # renamed 14 Feb 2026 ("Useful Information - " added)
    "protocol-of-artificial-insemination-ai": "useful-information---protocol-of-artificial-insemination-ai",
}


def redirect_page_html(target_url):
    """A minimal redirect page: canonical + instant refresh + a plain link."""
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">'
            '<title>Moved | Khyber Traders</title>'
            f'<link rel="canonical" href="{target_url}">'
            f'<meta http-equiv="refresh" content="0; url={target_url}">'
            f'<script>location.replace("{target_url}")</script>'
            '</head><body>'
            f'<p>This page has moved: <a href="{target_url}">{target_url}</a></p>'
            '</body></html>\n')


# Pages whose content changed without a product edit in the admin panel,
# so the sitemap's lastmod can say so. Key "" is the homepage.
CONTENT_UPDATED = {
    "": "2026-12-17",
    VACCINE_CHART_SLUG: "2026-12-17",
    AI_CHART_SLUG: "2026-12-17",
    FATTENING_CHART_SLUG: "2026-12-17",
}


def rotated_related(rows_in_cat, name, n=4):
    """Pick n neighbours that follow this product in its category (wrapping
    around), in-stock first. Each product then gets linked from about n
    others, instead of the first few products getting every link."""
    names = [r['name'] for r in rows_in_cat]
    i = names.index(name) if name in names else -1
    others = rows_in_cat[i + 1:] + rows_in_cat[:max(i, 0)] if i >= 0 else list(rows_in_cat)
    others = [r for r in others if r['name'] != name]
    ordered = [r for r in others if r.get('inStock', True) is not False] + \
              [r for r in others if r.get('inStock', True) is False]
    return ordered[:n]
