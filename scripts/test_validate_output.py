"""Tests for validate_output.py, using throwaway fixture trees (never the
real repo output) so both the "valid output passes" and "broken output is
caught" paths are covered without depending on live generator state.
"""
import json

import pytest

from validate_output import validate


def _write_minimal_valid_tree(root):
    """Builds the smallest tree that should pass validate() cleanly: one
    product in one category, with matching /s/, /c/, and sitemap files."""
    name = 'Royal CAINA Steel Needle 3/4" (I.M)'  # deliberately has a quote,
    # to guard against the HTML/JSON-escaping false positive this file's
    # own history already hit once (see validate_output.py's name_variants).
    slug = "royal-caina-steel-needle-34-im"
    category = "steel needles"
    cat_slug = "steel-needles"

    products = [{
        "category": category,
        "name": name,
        "slug": slug,
        "inStock": True,
        "priceDisplay": "Rs 1000",
    }]
    (root / "products.json").write_text(json.dumps(products), encoding="utf-8")

    # Real generated pages are always well over the 200-byte truncation
    # floor; these fixtures pad with an HTML comment to stay realistic
    # rather than weakening that check for the sake of a smaller fixture.
    padding = f"<!-- {'x' * 200} -->"

    (root / "s").mkdir()
    escaped_name = "Royal CAINA Steel Needle 3/4&quot; (I.M)"
    product_html = (
        f"<!DOCTYPE html><html><head><title>{escaped_name}</title></head>"
        f"<body><h1>{escaped_name}</h1>{padding}</body></html>"
    )
    (root / "s" / f"{slug}.html").write_text(product_html, encoding="utf-8")

    (root / "c").mkdir()
    (root / "c" / f"{cat_slug}.html").write_text(
        "<!DOCTYPE html><html><head><title>Steel Needles</title></head>"
        f"<body><h1>Steel Needles</h1>{padding}</body></html>",
        encoding="utf-8",
    )

    sitemap_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "<url><loc>https://animalhealth.pk/</loc></url>\n"
        "<url><loc>https://animalhealth.pk/policy.html</loc></url>\n"
        f"<url><loc>https://animalhealth.pk/c/{cat_slug}.html</loc></url>\n"
        f"<url><loc>https://animalhealth.pk/s/{slug}.html</loc></url>\n"
        "</urlset>\n"
    )
    (root / "sitemap.xml").write_text(sitemap_xml, encoding="utf-8")
    (root / "sitemap.html").write_text(
        "<!DOCTYPE html><html><body>sitemap</body></html>", encoding="utf-8"
    )
    return products, slug, cat_slug


class TestValidOutputPasses:
    def test_minimal_valid_tree_has_no_problems(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        assert validate(tmp_path) == []

    def test_quoted_name_only_escaped_in_html_is_not_flagged(self, tmp_path):
        # Regression test for a real false positive this validator hit on
        # its first run against the live repo: a product name containing a
        # literal `"` is only ever embedded HTML-escaped, never raw.
        _write_minimal_valid_tree(tmp_path)
        assert validate(tmp_path) == []


class TestMissingFiles:
    def test_missing_products_json(self, tmp_path):
        problems = validate(tmp_path)
        assert any("products.json does not exist" in p for p in problems)

    def test_missing_product_page(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "s" / "royal-caina-steel-needle-34-im.html").unlink()
        problems = validate(tmp_path)
        assert any("missing s/royal-caina-steel-needle-34-im.html" in p for p in problems)

    def test_missing_category_page(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "c" / "steel-needles.html").unlink()
        problems = validate(tmp_path)
        assert any("missing c/steel-needles.html" in p for p in problems)

    def test_missing_sitemap_xml(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "sitemap.xml").unlink()
        problems = validate(tmp_path)
        assert any("sitemap.xml does not exist" in p for p in problems)

    def test_missing_sitemap_html(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "sitemap.html").unlink()
        problems = validate(tmp_path)
        assert any("sitemap.html does not exist" in p for p in problems)


class TestMalformedData:
    def test_invalid_json(self, tmp_path):
        (tmp_path / "products.json").write_text("{not valid json", encoding="utf-8")
        problems = validate(tmp_path)
        assert any("not valid JSON" in p for p in problems)

    def test_empty_products_list(self, tmp_path):
        (tmp_path / "products.json").write_text("[]", encoding="utf-8")
        problems = validate(tmp_path)
        assert any("empty or not a list" in p for p in problems)

    def test_slug_mismatch(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        data = json.loads((tmp_path / "products.json").read_text())
        data[0]["slug"] = "wrong-slug"
        (tmp_path / "products.json").write_text(json.dumps(data), encoding="utf-8")
        problems = validate(tmp_path)
        assert any("!= get_clean_slug(name)" in p for p in problems)

    def test_missing_required_key(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        data = json.loads((tmp_path / "products.json").read_text())
        del data[0]["priceDisplay"]
        (tmp_path / "products.json").write_text(json.dumps(data), encoding="utf-8")
        problems = validate(tmp_path)
        assert any("missing keys" in p for p in problems)


class TestBrokenHtml:
    def test_truncated_product_page(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "s" / "royal-caina-steel-needle-34-im.html").write_text("<html>", encoding="utf-8")
        problems = validate(tmp_path)
        assert any("looks truncated" in p for p in problems)

    def test_unbalanced_tags(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        broken = (
            "<!DOCTYPE html><html><head><title>x</title></head>"
            "<body><div><h1>Royal CAINA Steel Needle 3/4&quot; (I.M)</h1></body></html>"
            + " " * 200  # pad past the truncation-length check
        )
        (tmp_path / "s" / "royal-caina-steel-needle-34-im.html").write_text(broken, encoding="utf-8")
        problems = validate(tmp_path)
        assert any("does not match innermost open tag" in p or "unclosed tag" in p for p in problems)


class TestSitemapCounting:
    def test_wrong_url_count(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        sitemap = (tmp_path / "sitemap.xml").read_text()
        # Remove one <url> entry so the count no longer matches products+categories.
        sitemap = sitemap.replace(
            '<url><loc>https://animalhealth.pk/policy.html</loc></url>\n', ""
        )
        (tmp_path / "sitemap.xml").write_text(sitemap, encoding="utf-8")
        problems = validate(tmp_path)
        assert any("expected" in p and "<loc> entries" in p for p in problems)

    def test_invalid_xml(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "sitemap.xml").write_text("<urlset><not-closed>", encoding="utf-8")
        problems = validate(tmp_path)
        assert any("not valid XML" in p for p in problems)


class TestVideosJson:
    def test_valid_videos_json_passes(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "videos.json").write_text(json.dumps([{"id": "RbDSSYwL2cY", "title": "x"}]), encoding="utf-8")
        assert validate(tmp_path) == []

    def test_missing_videos_json_is_fine(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        assert validate(tmp_path) == []

    def test_bad_video_id_caught(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "videos.json").write_text(json.dumps([{"id": "<script>", "title": "x"}]), encoding="utf-8")
        assert any("invalid YouTube id" in p for p in validate(tmp_path))

    def test_invalid_json_caught(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        (tmp_path / "videos.json").write_text("[{", encoding="utf-8")
        assert any("videos.json is not valid JSON" in p for p in validate(tmp_path))


class TestEmojiNames:
    def test_name_shown_without_emoji_is_accepted(self, tmp_path):
        _write_minimal_valid_tree(tmp_path)
        from pagegen_helpers import get_clean_slug
        data = json.loads((tmp_path / "products.json").read_text())
        data[0]["name"] = 'Royal CAINA Steel Needle 3/4" (I.M) \U0001F1EA\U0001F1F8'
        new_slug = get_clean_slug(data[0]["name"])
        old_page = tmp_path / "s" / f"{data[0]['slug']}.html"
        old_page.rename(tmp_path / "s" / f"{new_slug}.html")  # page shows the name without the flag
        sitemap = tmp_path / "sitemap.xml"
        sitemap.write_text(sitemap.read_text().replace(data[0]["slug"], new_slug), encoding="utf-8")
        data[0]["slug"] = new_slug
        (tmp_path / "products.json").write_text(json.dumps(data), encoding="utf-8")
        assert validate(tmp_path) == []
