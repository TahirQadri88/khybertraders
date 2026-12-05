"""Writes videos.json from the YouTube channel's public RSS feed, so new
reels show up on the homepage's video section without anyone editing the
site. Run by sync_products.yml; needs no API key.

The feed only lists the latest 15 uploads, which is all the section shows.
If the fetch or parse fails, the existing videos.json is left untouched
rather than overwritten with nothing.
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UCTWqNuE97syFhmiCUTlejUQ"  # youtube.com/@animalhealthpk
FEED_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
OUT = Path(__file__).resolve().parent.parent / "videos.json"

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}


def parse_feed(xml_text):
    """Returns [{id, title, headline, series, published, isShort}], newest
    first. Titles look like "<question> | فارم کی بات، قسط ۳"; headline is
    the part before the first " | ", series the rest."""
    root = ET.fromstring(xml_text)
    videos = []
    for entry in root.findall("a:entry", NS):
        vid = (entry.findtext("yt:videoId", default="", namespaces=NS) or "").strip()
        title = (entry.findtext("a:title", default="", namespaces=NS) or "").strip()
        if not vid or not title:
            continue
        link = entry.find("a:link", NS)
        href = link.get("href", "") if link is not None else ""
        headline, _, series = title.partition(" | ")
        videos.append({
            "id": vid,
            "title": title,
            "headline": headline.strip(),
            "series": series.strip(),
            "published": (entry.findtext("a:published", default="", namespaces=NS) or "")[:10],
            "isShort": "/shorts/" in href,
        })
    videos.sort(key=lambda v: v["published"], reverse=True)
    return videos


def main():
    try:
        with urllib.request.urlopen(FEED_URL, timeout=20) as resp:
            videos = parse_feed(resp.read().decode("utf-8"))
    except Exception as e:  # network or parse problem: keep the last good file
        print(f"YouTube feed unavailable ({e}); leaving videos.json unchanged.")
        return 0
    if not videos:
        print("YouTube feed returned no videos; leaving videos.json unchanged.")
        return 0
    OUT.write_text(json.dumps(videos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote videos.json ({len(videos)} videos).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
