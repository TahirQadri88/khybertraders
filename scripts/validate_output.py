"""Post-generation sanity checks for scripts/generate_pages.py's output.

Run after the generator and before the commit step (see sync_products.yml),
so a broken generator run fails the workflow loudly instead of silently
committing and deploying bad HTML/JSON. This is deliberately cheap and
structural -- it does not fetch Firestore or re-derive the generator's own
business logic, just checks that what it wrote is internally consistent
and not truncated/malformed.

Can also be run by hand after a local generator run:
    python scripts/validate_output.py
"""
import html
import json
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

from pagegen_helpers import get_clean_slug, strip_emoji

SITEMAP_NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class _TagBalanceChecker(HTMLParser):
    """Minimal structural check: every opened tag gets closed, in order.
    Not a full HTML validator -- just enough to catch a truncated template
    or a stray unescaped '<' leaking in from product data."""

    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag not in self.VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.VOID_TAGS:
            return
        if not self.stack:
            self.errors.append(f"</{tag}> with no matching open tag")
            return
        if self.stack[-1] == tag:
            self.stack.pop()
            return
        self.errors.append(f"</{tag}> does not match innermost open tag <{self.stack[-1]}>")
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.stack.pop()
            if self.stack:
                self.stack.pop()


def check_html_structure(html_text: str) -> list:
    parser = _TagBalanceChecker()
    parser.feed(html_text)
    errors = list(parser.errors)
    if parser.stack:
        errors.append(f"unclosed tag(s) at end of document: {parser.stack}")
    return errors


def validate(repo_root: Path) -> list:
    """Returns a list of human-readable problem strings; empty means OK."""
    problems = []

    products_path = repo_root / "products.json"
    if not products_path.exists():
        return ["products.json does not exist"]

    try:
        products = json.loads(products_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"products.json is not valid JSON: {e}"]

    if not isinstance(products, list) or not products:
        return ["products.json is empty or not a list"]

    required_keys = {"category", "name", "slug", "inStock", "priceDisplay"}
    categories = set()
    for i, p in enumerate(products):
        missing = required_keys - p.keys()
        if missing:
            problems.append(f"products.json[{i}] ({p.get('name', '?')!r}) missing keys: {missing}")
            continue
        if not p["name"].strip():
            problems.append(f"products.json[{i}] has an empty name")
            continue
        expected_slug = get_clean_slug(p["name"])
        if p["slug"] != expected_slug:
            problems.append(
                f"products.json[{i}] ({p['name']!r}): slug {p['slug']!r} != "
                f"get_clean_slug(name) {expected_slug!r}"
            )
        categories.add(p["category"])

        page_path = repo_root / "s" / f"{p['slug']}.html"
        if not page_path.exists():
            problems.append(f"missing s/{p['slug']}.html for product {p['name']!r}")
            continue
        html_text = page_path.read_text(encoding="utf-8")
        if len(html_text) < 200:
            problems.append(f"s/{p['slug']}.html looks truncated ({len(html_text)} bytes)")
        # The name is never embedded raw -- it's HTML-escaped in markup
        # (e.g. a literal `"` becomes `&quot;`) and JSON-escaped inside the
        # embedded window.__PRODUCT__ object (e.g. `"` becomes `\"`), so
        # check for any of those forms rather than the raw string.
        # Visible text drops emoji (brand rule), so the emoji-free form counts too.
        shown = strip_emoji(p["name"])
        name_variants = {
            p["name"],
            html.escape(p["name"]),
            json.dumps(p["name"])[1:-1],
            shown,
            html.escape(shown),
        }
        if not any(variant in html_text for variant in name_variants):
            problems.append(f"s/{p['slug']}.html does not contain the product's own name in any form")
        for err in check_html_structure(html_text):
            problems.append(f"s/{p['slug']}.html: {err}")

    for cat in sorted(categories):
        cat_slug = get_clean_slug(cat)
        page_path = repo_root / "c" / f"{cat_slug}.html"
        if not page_path.exists():
            problems.append(f"missing c/{cat_slug}.html for category {cat!r}")
            continue
        html_text = page_path.read_text(encoding="utf-8")
        if len(html_text) < 200:
            problems.append(f"c/{cat_slug}.html looks truncated ({len(html_text)} bytes)")
        for err in check_html_structure(html_text):
            problems.append(f"c/{cat_slug}.html: {err}")

    sitemap_path = repo_root / "sitemap.xml"
    if not sitemap_path.exists():
        problems.append("sitemap.xml does not exist")
    else:
        try:
            root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
        except ET.ParseError as e:
            problems.append(f"sitemap.xml is not valid XML: {e}")
        else:
            locs = root.findall(".//sm:loc", SITEMAP_NS)
            expected_count = 2 + len(categories) + len(products)  # home + policy + categories + products
            if len(locs) != expected_count:
                problems.append(
                    f"sitemap.xml has {len(locs)} <loc> entries, expected {expected_count} "
                    f"(2 fixed + {len(categories)} categories + {len(products)} products)"
                )

    sitemap_html_path = repo_root / "sitemap.html"
    if not sitemap_html_path.exists():
        problems.append("sitemap.html does not exist")
    elif "</html>" not in sitemap_html_path.read_text(encoding="utf-8"):
        problems.append("sitemap.html looks truncated (no closing </html>)")

    videos_path = repo_root / "videos.json"
    if videos_path.exists():
        try:
            videos = json.loads(videos_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            problems.append(f"videos.json is not valid JSON: {e}")
        else:
            if not isinstance(videos, list):
                problems.append("videos.json is not a list")
            else:
                for i, v in enumerate(videos):
                    vid = v.get("id", "") if isinstance(v, dict) else ""
                    if not (isinstance(vid, str) and len(vid) == 11 and vid.replace("-", "").replace("_", "").isalnum()):
                        problems.append(f"videos.json[{i}] has an invalid YouTube id {vid!r}")
                    elif not (v.get("title") or "").strip():
                        problems.append(f"videos.json[{i}] ({vid}) has no title")

    return problems


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent.parent
    found = validate(repo_root)
    if found:
        print(f"FOUND {len(found)} PROBLEM(S) IN GENERATED OUTPUT:")
        for problem in found:
            print(f"  - {problem}")
        sys.exit(1)
    print("Generated output passed all validation checks.")
