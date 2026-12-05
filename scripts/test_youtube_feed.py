"""Tests for youtube_feed.parse_feed, against a fixture shaped like the
real channel feed (no network)."""
from youtube_feed import parse_feed

FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/" xmlns="http://www.w3.org/2005/Atom">
 <title>Khyber Traders (AnimalHealth.PK)</title>
 <entry>
  <yt:videoId>KRTt3HLQavk</yt:videoId>
  <title>پی پی آر (PPR): بکری کی آنکھ ناک بہہ رہی ہے؟ | فارم کی بات، قسط ۱</title>
  <link rel="alternate" href="https://www.youtube.com/shorts/KRTt3HLQavk"/>
  <published>2026-11-22T10:00:00+00:00</published>
 </entry>
 <entry>
  <yt:videoId>RbDSSYwL2cY</yt:videoId>
  <title>قربانی کا جانور کھاتا تو بہت ہے… لیکن بنتا نہیں؟ | فارم کی بات، قسط ۷</title>
  <link rel="alternate" href="https://www.youtube.com/shorts/RbDSSYwL2cY"/>
  <published>2026-12-04T10:00:00+00:00</published>
 </entry>
 <entry>
  <yt:videoId>abcdefghijk</yt:videoId>
  <title>A long-form video with no series</title>
  <link rel="alternate" href="https://www.youtube.com/watch?v=abcdefghijk"/>
  <published>2026-11-30T10:00:00+00:00</published>
 </entry>
 <entry>
  <title>Entry missing its id is skipped</title>
 </entry>
</feed>"""


def test_newest_first_and_skips_incomplete_entries():
    vids = parse_feed(FEED)
    assert [v["id"] for v in vids] == ["RbDSSYwL2cY", "abcdefghijk", "KRTt3HLQavk"]


def test_title_split_into_headline_and_series():
    v = parse_feed(FEED)[0]
    assert v["headline"] == "قربانی کا جانور کھاتا تو بہت ہے… لیکن بنتا نہیں؟"
    assert v["series"] == "فارم کی بات، قسط ۷"
    assert v["published"] == "2026-12-04"


def test_short_vs_regular_video():
    by_id = {v["id"]: v for v in parse_feed(FEED)}
    assert by_id["RbDSSYwL2cY"]["isShort"] is True
    assert by_id["abcdefghijk"]["isShort"] is False
    assert by_id["abcdefghijk"]["series"] == ""
    assert by_id["abcdefghijk"]["headline"] == "A long-form video with no series"
