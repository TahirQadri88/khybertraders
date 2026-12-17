from pagegen_helpers import (chart_text_html, schedule_link_html, RESOURCE_SEO, VACCINE_CHART_SLUG,
                             AI_CHART_SLUG, FATTENING_CHART_SLUG)


def test_schedule_text_only_on_vaccine_chart():
    html = chart_text_html(VACCINE_CHART_SLUG)
    for word in ("FMD vaccine schedule", "Twice a year", "منہ کھر", "lang=\"ur\""):
        assert word in html
    assert chart_text_html("some-other-product") == ""


def test_schedule_link_only_for_vaccines():
    assert VACCINE_CHART_SLUG in schedule_link_html("Vaccines", "https://x")
    assert FATTENING_CHART_SLUG in schedule_link_html("Toxin Binders", "https://x")
    assert schedule_link_html("Ear Tags for Cattle & Goats", "https://x") == ""


def test_vaccine_seo_title_fits():
    title, desc, h1, sub = RESOURCE_SEO[VACCINE_CHART_SLUG]
    for d in ("FMD", "HS", "LSD", "PPR"):
        assert d in title
    assert len(desc) <= 170


def test_other_charts_have_text_and_titles():
    for slug in (AI_CHART_SLUG, FATTENING_CHART_SLUG):
        html = chart_text_html(slug)
        assert 'lang="ur"' in html and html.count("vt-row") >= 8
        title, desc, h1, sub = RESOURCE_SEO[slug]
        assert len(h1) <= 50 and len(title) <= 80
        assert len(desc) <= 170
