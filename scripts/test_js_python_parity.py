"""Cross-language consistency check for slug/title logic.

getCleanSlug() and catTitle() exist independently in three places that
can't share a single source: assets/cart.js (loaded by index.html and
every generated /s/ and /c/ page), admin.html (its own private copy,
since it can't also load cart.js -- both call firebase.initializeApp()
at module scope, so loading both throws a duplicate-app error), and
pagegen_helpers.py's get_clean_slug()/cat_title() (used server-side by
the page generator).

These three independent implementations have already caused two real
bugs in this project when they silently drifted: a product name ending
in an emoji flag produced a client-side link the generator didn't
reproduce, and a product rename left the client slug and the generated
filename out of sync. Physically merging the three isn't practical (see
above), so this test is the actual fix: it runs a fixed list of real
and edge-case names through all three implementations and fails loudly
if any of them disagree, instead of letting drift ship silently.

Requires `node` on PATH (present on GitHub's ubuntu-latest runners by
default; no extra setup step needed).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from pagegen_helpers import get_clean_slug, cat_title, wa_desc_html, fmt_price, strip_emoji

REPO_ROOT = Path(__file__).resolve().parent.parent

# Real product/category names (including the two that already caused
# bugs) plus deliberately tricky edge cases.
SLUG_FIXTURES = [
    "Heavy Gold 5 in 1 Powder 20kg",
    "Feed Premix & Minerals Mixture",
    "Dilphes (HS Vaccine) 100ml Spain 🇪🇸",
    "Royal CAINA ®️ Original Steel Needles 17G and 16G and 18G 3/4\" (I.M)",
    "Lactosol (4 in 1) 20 kg",
    "Lactosol   4 in 1",
    "",
]

TITLE_FIXTURES = [
    # Every category currently live in Firestore (keep this list in sync by
    # re-checking products.json's distinct `category` values if this test
    # ever needs updating), plus the hyphenated-word edge case
    # ("anti-lice") that caused a real display mismatch: cart.js's catTitle
    # used to capitalize only the leading letter of "anti-lice" ("Anti-lice")
    # while Python's str.title()-based cat_title capitalized both halves
    # ("Anti-Lice"), because a hyphen is a word boundary for .title() but
    # cart.js's old regex treated "anti-lice" as a single non-whitespace
    # token. Fixed in cart.js's catTitle; this fixture prevents it recurring.
    "anti-lice shampoo for cattle",
    "butter milk for fattening cattle",
    "calcium & vitamin supplements",
    "calving & fertility care",
    "dewromer drenches",
    "drench guns and drencher syringes",
    "ear tags for cattle & goats",
    "feed premix & minerals mixture",
    "feeders and nipples",
    "gripe water",
    "ivomec & other skin inj.",
    "liver tonic / growth promoter / digestive support",
    "protocol of artificial insemination (ai)",
    "some basics for fattening & qurbani animals",
    "steel needles and reusable injectors for vet use",
    "toxin binders",
    "vaccine chart and dosage schedule",
    "vaccines",
]


def _extract_js_function(source: str, name: str) -> str:
    """Pulls a top-level `function NAME(...) { ... }` body out of a JS
    file by brace counting, so the test runs the *actual* shipped
    function text rather than a hand-copied stand-in that could drift
    from the real implementation on its own."""
    marker = f"function {name}("
    start = source.index(marker)
    brace_start = source.index("{", start)
    depth = 0
    for i in range(brace_start, len(source)):
        if source[i] == "{":
            depth += 1
        elif source[i] == "}":
            depth -= 1
            if depth == 0:
                return source[start:i + 1]
    raise ValueError(f"Could not find end of function {name}")


def _run_js(js_source: str, calls: list) -> list:
    """Runs one or more JS function source blocks in Node, calling
    each name in `calls` (a list of (function_name, arg) tuples) and
    returning the JSON-decoded results in order."""
    if shutil.which("node") is None:
        pytest.skip("node is not available in this environment")
    results_expr = ",".join(
        f"{fn}({json.dumps(arg)})" for fn, arg in calls
    )
    script = f"{js_source}\nconsole.log(JSON.stringify([{results_expr}]));"
    proc = subprocess.run(
        ["node", "-e", script],
        capture_output=True, text=True, timeout=10,
    )
    assert proc.returncode == 0, f"node failed: {proc.stderr}"
    return json.loads(proc.stdout)


class TestSlugParityAcrossCartJsAndPython:
    def test_cart_js_matches_python(self):
        cart_js = (REPO_ROOT / "assets" / "cart.js").read_text(encoding="utf-8")
        js_fn = _extract_js_function(cart_js, "getCleanSlug")
        calls = [("getCleanSlug", name) for name in SLUG_FIXTURES]
        js_results = _run_js(js_fn, calls)
        for name, js_result in zip(SLUG_FIXTURES, js_results):
            py_result = get_clean_slug(name)
            assert js_result == py_result, (
                f"getCleanSlug({name!r}) diverges: "
                f"cart.js={js_result!r} python={py_result!r}"
            )


class TestSlugParityAcrossAdminHtmlAndPython:
    def test_admin_html_matches_python(self):
        admin_html = (REPO_ROOT / "admin.html").read_text(encoding="utf-8")
        js_fn = _extract_js_function(admin_html, "getCleanSlug")
        calls = [("getCleanSlug", name) for name in SLUG_FIXTURES]
        js_results = _run_js(js_fn, calls)
        for name, js_result in zip(SLUG_FIXTURES, js_results):
            py_result = get_clean_slug(name)
            assert js_result == py_result, (
                f"admin.html getCleanSlug({name!r}) diverges: "
                f"admin.html={js_result!r} python={py_result!r}"
            )


class TestCatTitleParityAcrossCartJsAndPython:
    def test_cart_js_matches_python(self):
        cart_js = (REPO_ROOT / "assets" / "cart.js").read_text(encoding="utf-8")
        js_fn = _extract_js_function(cart_js, "catTitle")
        calls = [("catTitle", name) for name in TITLE_FIXTURES]
        js_results = _run_js(js_fn, calls)
        for name, js_result in zip(TITLE_FIXTURES, js_results):
            py_result = cat_title(name)
            assert js_result == py_result, (
                f"catTitle({name!r}) diverges: "
                f"cart.js={js_result!r} python={py_result!r}"
            )


DESC_FIXTURES = [
    "*BABY GOAT NIPPLES with CAP* \u2705 Easy Feed",
    "Power V Mix Turkey 5kg*",
    "\U0001F404 *Qurbani / Fattening Animals \u2014 Basics*\nLine two",
    "Farmer's choice <b>\"strong\"</b> & more",
    "#Vaccinate_Your_Herd",
    "*Dose:* 2 ml\nدودھ دینے والی گائے کے لیے۔\nگائے 60 ml\n*منہ کھر*",
    "",
]


class TestDescParityAcrossCartJsAndPython:
    def test_cart_js_matches_python(self):
        cart_js = (REPO_ROOT / "assets" / "cart.js").read_text(encoding="utf-8")
        js_fn = _extract_js_function(cart_js, "waDescHtml")
        js_results = _run_js(js_fn, [("waDescHtml", d) for d in DESC_FIXTURES])
        for d, js_result in zip(DESC_FIXTURES, js_results):
            assert js_result == wa_desc_html(d), (
                f"waDescHtml({d!r}) diverges: cart.js={js_result!r} python={wa_desc_html(d)!r}"
            )


def test_index_chart_images_match_python_charts():
    import os, re
    from pagegen_helpers import CHARTS
    src = open(os.path.join(os.path.dirname(__file__), "..", "index.html"), encoding="utf-8").read()
    pairs = dict(re.findall(r"\['(useful-information[^']+)', '([a-z-]+)'\]", src))
    assert pairs == {slug: key for slug, (key, _alt) in CHARTS.items()}


PRICE_FIXTURES = [
    "Rs 500", "Rs. 10000", "Rs.40000", "Rs 12,500", "Rs 80/-", "2000", "380",
    "@235 (Rs 9400)", "Free to Download", "", "Rs. 12,500", "PKR 1500",
]


class TestPriceParityAcrossCartJsAndPython:
    def test_cart_js_matches_python(self):
        cart_js = (REPO_ROOT / "assets" / "cart.js").read_text(encoding="utf-8")
        js_fn = _extract_js_function(cart_js, "fmtPrice")
        js_results = _run_js(js_fn, [("fmtPrice", p) for p in PRICE_FIXTURES])
        for p, js_result in zip(PRICE_FIXTURES, js_results):
            assert js_result == fmt_price(p), f"fmtPrice({p!r}): cart.js={js_result!r} python={fmt_price(p)!r}"


EMOJI_FIXTURES = [
    "Aftodoll 50ml Turkey \U0001F1F9\U0001F1F7 \u2611\ufe0fCompany Stock",
    "Royal CAINA \u00ae\ufe0f Original Steel Needles",
    "\U0001F404\U0001F411 Protect your livestock\n\u2705 Deworming \u2705 Minerals",
    "BABY GOAT NIPPLES with CAP \u2705 Easy Feeding",
    "Dilphes (HS Vaccine) 100ml Spain \U0001F1EA\U0001F1F8",
    "\u0641\u0627\u0631\u0645 \u06a9\u06cc \u0628\u0627\u062a \u2014 Rs. 12,500 \u00a9",
    "",
]


class TestStripEmojiParityAcrossCartJsAndPython:
    def test_cart_js_matches_python(self):
        cart_js = (REPO_ROOT / "assets" / "cart.js").read_text(encoding="utf-8")
        js_fn = _extract_js_function(cart_js, "stripEmoji")
        js_results = _run_js(js_fn, [("stripEmoji", s) for s in EMOJI_FIXTURES])
        for s, js_result in zip(EMOJI_FIXTURES, js_results):
            assert js_result == strip_emoji(s), f"stripEmoji({s!r}): cart.js={js_result!r} python={strip_emoji(s)!r}"

    def test_expected_output(self):
        assert strip_emoji(EMOJI_FIXTURES[0]) == "Aftodoll 50ml Turkey Company Stock"
        assert strip_emoji(EMOJI_FIXTURES[1]) == "Royal CAINA \u00ae Original Steel Needles"
        assert strip_emoji(EMOJI_FIXTURES[2]) == "Protect your livestock\nDeworming Minerals"
        assert strip_emoji(EMOJI_FIXTURES[5]) == EMOJI_FIXTURES[5]


def test_dewromer_shown_as_dewormer():
    assert cat_title("dewromer drenches") == "Dewormer Drenches"
    assert get_clean_slug("dewromer drenches") == "dewromer-drenches"  # URL unchanged


def test_index_pack_photos_match_python():
    import os, re
    from pagegen_helpers import PACK_PHOTOS
    root = os.path.join(os.path.dirname(__file__), "..")
    src = open(os.path.join(root, "index.html"), encoding="utf-8").read()
    block = src[src.index("const PACK_PHOTOS"):src.index("const withPackPhoto")]
    assert dict(re.findall(r"\['([^']+)', '(packs/[^']+)'\]", block)) == PACK_PHOTOS
    for f in PACK_PHOTOS.values():
        assert os.path.exists(os.path.join(root, "images", f)), f


class TestPricePreviewParityAcrossAdminAndPython:
    """The admin panel previews how a typed price will appear on the site;
    its fmtPrice copy must match fmt_price exactly."""
    def test_admin_html_matches_python(self):
        admin_html = (REPO_ROOT / "admin.html").read_text(encoding="utf-8")
        js_fn = _extract_js_function(admin_html, "fmtPrice")
        js_results = _run_js(js_fn, [("fmtPrice", p) for p in PRICE_FIXTURES])
        for p, js_result in zip(PRICE_FIXTURES, js_results):
            assert js_result == fmt_price(p), f"admin fmtPrice({p!r}): {js_result!r} python={fmt_price(p)!r}"
