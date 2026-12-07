"""Tests for the pure helpers in pagegen_helpers.py.

Run with: python -m pytest scripts/ -q
(No Firestore credentials or network access needed — these are the only
pure, dependency-free functions in the generator, split out specifically
so they can be tested in isolation. See CLAUDE.md / repo history for two
real production bugs this module's edge cases are regression tests for:
a trailing-hyphen slug from a product name ending in an emoji flag, and
a slug/filename mismatch from a product rename.)
"""
from pagegen_helpers import (
    get_clean_slug,
    parse_price_num,
    cat_title,
    truncate_meta,
    cld_optimize,
    icon_for,
    wa_desc_html,
    fmt_price,
)


class TestGetCleanSlug:
    def test_basic_name(self):
        assert get_clean_slug("Heavy Gold 5 in 1 Powder 20kg") == "heavy-gold-5-in-1-powder-20kg"

    def test_ampersand_becomes_and(self):
        assert get_clean_slug("Feed Premix & Minerals Mixture") == "feed-premix-and-minerals-mixture"

    def test_trailing_emoji_flag_leaves_trailing_hyphen(self):
        # Regression test: "Dilphes (HS Vaccine) 100ml Spain 🇪🇸" produced
        # the live slug "dilphes-hs-vaccine-100ml-spain-" (trailing hyphen,
        # no 404) because the flag emoji is stripped as a non a-z0-9 char
        # but the space before it already became a hyphen. Any change to
        # this function must keep producing that same slug for this name,
        # since it's what the live product page is actually named.
        assert get_clean_slug("Dilphes (HS Vaccine) 100ml Spain 🇪🇸") == "dilphes-hs-vaccine-100ml-spain-"

    def test_parentheses_are_stripped_not_replaced(self):
        assert get_clean_slug("Royal CAINA (R) Original Steel Needles") == "royal-caina-r-original-steel-needles"

    def test_multiple_spaces_collapse_to_one_hyphen(self):
        assert get_clean_slug("Lactosol   4 in 1") == "lactosol-4-in-1"

    def test_empty_and_none_return_empty_string(self):
        assert get_clean_slug("") == ""
        assert get_clean_slug(None) == ""


class TestParsePriceNum:
    def test_extracts_digits_with_thousands_separator(self):
        assert parse_price_num("Rs. 3,500") == "3500"

    def test_extracts_first_number_only(self):
        assert parse_price_num("Rs 2000 (per bag)") == "2000"

    def test_no_digits_returns_none(self):
        assert parse_price_num("Price on confirmation") is None

    def test_empty_and_none_return_none(self):
        assert parse_price_num("") is None
        assert parse_price_num(None) is None


class TestCatTitle:
    def test_title_cases_category(self):
        assert cat_title("vaccines") == "Vaccines"

    def test_lowercases_and_for_of(self):
        assert cat_title("feed premix and minerals mixture") == "Feed Premix and Minerals Mixture"
        assert cat_title("steel needles for vet use") == "Steel Needles for Vet Use"
        assert cat_title("protocol of artificial insemination") == "Protocol of Artificial Insemination"


class TestTruncateMeta:
    def test_short_text_unchanged(self):
        text = "A short description."
        assert truncate_meta(text) == text

    def test_long_text_truncated_at_word_boundary(self):
        text = "word " * 50  # well over the default 157-char limit
        result = truncate_meta(text)
        assert len(result) <= 158  # limit + ellipsis char
        assert result.endswith("…")
        assert not result[:-1].endswith(" ")  # no dangling space before the ellipsis

    def test_trailing_punctuation_stripped_before_ellipsis(self):
        text = ("Clostridial vaccine for cattle, sheep and goats, protects against " * 3) + "enterotoxemia,"
        result = truncate_meta(text, limit=60)
        assert result.endswith("…")
        assert result[-2] not in ".,;:—-"

    def test_custom_limit_respected(self):
        text = "a" * 100
        assert truncate_meta(text, limit=10) == "aaaaaaaaaa…"


class TestCldOptimize:
    def test_rewrites_cloudinary_upload_url(self):
        url = "https://res.cloudinary.com/dkay9chpe/image/upload/v123/khybertraders/products/abc.jpg"
        result = cld_optimize(url, 450)
        assert "/upload/w_450,q_auto,f_auto,c_limit/" in result
        assert result.startswith("https://res.cloudinary.com/dkay9chpe/image/upload/w_450,q_auto,f_auto,c_limit/v123/")

    def test_non_cloudinary_url_passed_through(self):
        url = "https://animalhealth.pk/images/og/vaccines.png"
        assert cld_optimize(url, 450) == url

    def test_empty_url_passed_through(self):
        assert cld_optimize("", 450) == ""
        assert cld_optimize(None, 450) is None


class TestIconFor:
    def test_exact_override_match(self):
        assert icon_for("vaccines") == "shield-virus"

    def test_keyword_fallback_match(self):
        assert icon_for("some new vaccine category") == "shield-virus"

    def test_no_match_falls_back_to_box(self):
        assert icon_for("completely unrelated category xyz") == "box-open"

    def test_case_and_whitespace_insensitive(self):
        assert icon_for("  VACCINES  ") == "shield-virus"

    def test_empty_and_none(self):
        assert icon_for("") == "box-open"
        assert icon_for(None) == "box-open"


class TestWaDescHtml:
    def test_whatsapp_bold_becomes_strong(self):
        assert wa_desc_html("*BABY GOAT NIPPLES with CAP* Easy Feed") == "<strong>BABY GOAT NIPPLES with CAP</strong> Easy Feed"

    def test_stray_asterisk_is_dropped(self):
        assert wa_desc_html("Power V Mix Turkey 5kg*") == "Power V Mix Turkey 5kg"

    def test_html_is_escaped_before_bolding(self):
        assert wa_desc_html('*<b>"x"</b>*') == "<strong>&lt;b&gt;&quot;x&quot;&lt;/b&gt;</strong>"

    def test_bold_never_spans_lines(self):
        assert wa_desc_html("*a\nb*") == "a\nb"

    def test_underscores_left_alone(self):
        # hashtags like #Vaccinate_Your_Herd must not turn into italics
        assert wa_desc_html("#Vaccinate_Your_Herd") == "#Vaccinate_Your_Herd"

    def test_empty(self):
        assert wa_desc_html("") == ""
        assert wa_desc_html(None) == ""


def test_charts_html_bilingual_with_pdfs():
    from pagegen_helpers import charts_html, CHARTS
    import os
    root = os.path.join(os.path.dirname(__file__), "..")
    for slug, (key, _alt) in CHARTS.items():
        out = charts_html(slug, "https://animalhealth.pk")
        for lang in ("english", "urdu"):
            for ext in ("webp", "jpg", "pdf"):
                assert f"/images/charts/{key}-{lang}.{ext}" in out
                assert os.path.exists(os.path.join(root, "images", "charts", f"{key}-{lang}.{ext}"))
        assert out.count('alt="') == 2
    assert charts_html("some-product", "https://animalhealth.pk") == ""


class TestFmtPrice:
    def test_plain_prices_become_brand_format(self):
        assert fmt_price("Rs 500") == "Rs. 500"
        assert fmt_price("Rs. 10000") == "Rs. 10,000"
        assert fmt_price("Rs.40000") == "Rs. 40,000"
        assert fmt_price("Rs 12,500") == "Rs. 12,500"
        assert fmt_price("Rs 80/-") == "Rs. 80"

    def test_bare_number_is_a_price(self):
        assert fmt_price("2000") == "Rs. 2,000"
        assert fmt_price("380") == "Rs. 380"

    def test_amount_inside_a_note_formatted_in_place(self):
        assert fmt_price("@235 (Rs 9400)") == "@235 (Rs. 9,400)"

    def test_non_prices_left_as_typed(self):
        assert fmt_price("Free to Download") == "Free to Download"
        assert fmt_price("") == ""
        assert fmt_price(None) == ""

    def test_idempotent(self):
        for raw in ["Rs 500", "Rs. 10000", "@235 (Rs 9400)", "2000"]:
            once = fmt_price(raw)
            assert fmt_price(once) == once


class TestSeoText:
    def test_product_title_uses_price_in_pakistan(self):
        from pagegen_helpers import seo_product_title
        assert seo_product_title("Punch 1000ml") == "Punch 1000ml Price in Pakistan | Khyber Traders"
        assert "Free Download" in seo_product_title("Vaccine chart", is_resource=True)

    def test_price_text(self):
        from pagegen_helpers import price_text
        assert price_text("Rs. 14,500", []) == "Rs. 14,500"
        assert price_text("", [{"price": "Rs. 2,500"}, {"price": "Rs. 1,500"}]) == "from Rs. 1,500"
        assert price_text("", [{"price": "Rs. 3,000"}, {"price": "Rs. 3,000"}]) == "Rs. 3,000"
        assert price_text("Contact for price", []) == ""

    def test_descriptions_fit_and_keep_urdu(self):
        from pagegen_helpers import seo_product_desc, seo_category_desc, cat_urdu
        ur = cat_urdu("vaccines")
        assert ur
        d = seo_product_desc("Aftodoll 50ml (FMD Vaccine) Turkey", "Rs. 7,500", "x" * 300, ur)
        assert len(d) <= 158 and ur in d and "Rs. 7,500" in d
        c = seo_category_desc("Vaccines", "y" * 300, 11, ur)
        assert len(c) <= 158 and ur in c and c.startswith("11 products")

    def test_unknown_category_has_no_urdu_line(self):
        # A category added in the admin panel later simply gets no Urdu line
        # (never a failed sync); add its name to CATEGORY_URDU when convenient.
        from pagegen_helpers import cat_urdu, CATEGORY_URDU
        assert cat_urdu("a brand new category") == ""
        assert all(k == k.strip().lower() and v for k, v in CATEGORY_URDU.items())


class TestSearchTermsInTitles:
    def test_product_type_word_added_only_when_missing(self):
        from pagegen_helpers import seo_product_title
        assert seo_product_title("IVERMECTIN SG 100ML", category="ivomec & other skin inj.").startswith("IVERMECTIN SG 100ML Injection Price in Pakistan")
        assert seo_product_title("PPR Vaccine Turkey (100 dose)", category="vaccines").startswith("PPR Vaccine Turkey (100 dose) Price")
        assert seo_product_title("ANTOX 9 100ml (Russia)", category="vaccines").startswith("ANTOX 9 100ml (Russia) Vaccine Price")
        assert seo_product_title("Oxanid Drench 1000ml", category="dewromer drenches").startswith("Oxanid Drench 1000ml Price")
        assert seo_product_title("Feeder", category="feeders and nipples") == "Feeder Price in Pakistan | Khyber Traders"

    def test_category_titles_use_search_words(self):
        from pagegen_helpers import seo_category_title
        assert seo_category_title("Vaccines", "vaccines").startswith("PPR, Lumpy Skin (LSD) & FMD Vaccine Price in Pakistan")
        assert seo_category_title("Gripe Water", "gripe water") == "Gripe Water: Wholesale Price in Pakistan | Khyber Traders"
