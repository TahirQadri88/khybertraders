"""Regenerates product-links.md and product-links-whatsapp.txt from the
current products.json -- a shareable, category-wise list of every live
product/category page link, for pasting into WhatsApp or sending to
customers/distributors.

This is a manual, run-when-needed utility (not part of the hourly
sync_products.yml pipeline) -- run it after products.json has changed and
you want a fresh copy to share:

    python scripts/generate_product_links.py

Reads products.json directly rather than hitting Firestore, since
products.json is already kept current by the hourly sync.

Does not regenerate product-links.pdf -- that's a styled (maroon/gold)
rendering of the same data via a headless-browser print-to-PDF, which
would need Playwright as a dependency for a document refreshed only
occasionally by hand. Ask a Claude Code session to re-render it from
this script's output instead when it goes stale.
"""
import json
from collections import defaultdict
from pathlib import Path

from pagegen_helpers import cat_title, get_clean_slug

BASE_URL = "https://animalhealth.pk"
REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_products():
    data = json.loads((REPO_ROOT / "products.json").read_text(encoding="utf-8"))
    by_category = defaultdict(list)
    for p in data:
        by_category[p["category"]].append(p)
    return data, by_category


def _write_markdown(all_products, by_category):
    lines = [
        "# Khyber Traders — Product Page Links (Category-wise)",
        "",
        f"Website: {BASE_URL}  ·  Total products: {len(all_products)}  ·  "
        f"Categories: {len(by_category)}",
        "",
        "_These links show a product/category image preview when shared on WhatsApp._",
        "",
    ]
    for cat in sorted(by_category):
        products = by_category[cat]
        cat_slug = get_clean_slug(cat)
        lines.append(f"## {cat_title(cat)}  ({len(products)} product{'s' if len(products) != 1 else ''})")
        lines.append(f"**Category link:** {BASE_URL}/c/{cat_slug}.html")
        lines.append("")
        for p in products:
            suffix = "  ⚠ OUT OF STOCK" if p.get("inStock") is False else ""
            lines.append(f"- {p['name']}{suffix}")
            lines.append(f"  {BASE_URL}/s/{p['slug']}.html")
        lines.append("")
    (REPO_ROOT / "product-links.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _write_whatsapp_txt(all_products, by_category):
    lines = [
        "*KHYBER TRADERS — PRODUCT LINKS*",
        BASE_URL,
        "",
    ]
    for cat in sorted(by_category):
        products = by_category[cat]
        cat_slug = get_clean_slug(cat)
        lines.append(f"*{cat_title(cat).upper()}*")
        lines.append(f"{BASE_URL}/c/{cat_slug}.html")
        for p in products:
            suffix = "  ⚠ OUT OF STOCK" if p.get("inStock") is False else ""
            lines.append(f"• {p['name']}{suffix}")
            lines.append(f"  {BASE_URL}/s/{p['slug']}.html")
        lines.append("")
    (REPO_ROOT / "product-links-whatsapp.txt").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    all_products, by_category = _load_products()
    _write_markdown(all_products, by_category)
    _write_whatsapp_txt(all_products, by_category)
    print(f"Regenerated product-links.md and product-links-whatsapp.txt "
          f"({len(all_products)} products, {len(by_category)} categories).")
