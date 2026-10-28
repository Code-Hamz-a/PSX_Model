from psx_ai.news.feeds import clean_html, parse_feed, tag

RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
<channel><title>Test</title>
<item>
  <title>KSE-100 gains 650 points as OGDC, PPL rally</title>
  <link>https://example.com/a</link>
  <guid>https://example.com/a</guid>
  <description>&lt;p&gt;The PSX closed higher as oil stocks surged.&lt;/p&gt;</description>
  <pubDate>Mon, 26 Oct 2026 17:20:14 +0500</pubDate>
  <media:content url="https://example.com/a.webp" medium="image"/>
</item>
<item>
  <title>SBP hikes policy rate on inflation concerns</title>
  <link>https://example.com/b</link>
  <description>&lt;style&gt;.chart { color: red; }&lt;/style&gt;&lt;p&gt;The central bank raised rates.&lt;/p&gt;</description>
  <pubDate>Mon, 26 Oct 2026 12:00:00 +0500</pubDate>
</item>
</channel></rss>"""


def test_parse_feed_fields():
    items = parse_feed(RSS, "Test")
    assert [i["link"] for i in items] == ["https://example.com/a", "https://example.com/b"]
    a = items[0]
    assert a["image"] == "https://example.com/a.webp"
    assert a["summary"] == "The PSX closed higher as oil stocks surged."
    assert a["published"].isoformat() == "2026-10-26T12:20:14+00:00"
    assert items[1]["id"] == "https://example.com/b"  # falls back to the link without a guid


def test_clean_html_drops_embedded_css():
    assert clean_html("<style>.x { a: b; }</style><p>Hello</p>") == "Hello"
    assert clean_html("Chart. .fpw-root { --navy: #0a2240; } Text") == "Chart. Text"


def test_tagging():
    a, b = (tag(i, {"OGDC", "PPL", "PSX"}) for i in parse_feed(RSS, "Test"))
    assert a["category"] == "PSX" and a["symbols"] == ["OGDC", "PPL"]
    assert "Corporate" in a["tags"] and a["sentiment"] == "Positive"
    assert b["category"] == "Economy" and b["symbols"] == [] and b["sentiment"] == "Negative"
