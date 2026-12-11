from src.scraper import parse_press_releases, parse_article_body

LISTING_HTML = """
<div class="blog-card__body">
  <p class="blog-card__date">December 1, 2026</p>
  <h2 class="blog-card__title blog-card__title--feature">
    <a href="https://hammerspace.com/release-one/">Release One Title</a>
  </h2>
  <p class="blog-card__excerpt">Excerpt one.</p>
</div>
<div class="blog-card__body">
  <p class="blog-card__date">November 23, 2026</p>
  <h2 class="blog-card__title">
    <a href="https://hammerspace.com/release-two/">Release Two Title</a>
  </h2>
  <p class="blog-card__excerpt">Excerpt two.</p>
</div>
"""


def test_parse_press_releases_returns_all_cards_in_order():
    releases, skipped = parse_press_releases(LISTING_HTML)
    assert skipped == 0
    assert len(releases) == 2
    assert releases[0].title == "Release One Title"
    assert releases[0].url == "https://hammerspace.com/release-one/"
    assert releases[0].date == "2026-12-01"
    assert releases[0].excerpt == "Excerpt one."
    assert releases[1].date == "2026-11-23"


def test_parse_press_releases_returns_empty_list_when_no_cards():
    assert parse_press_releases("<html><body>no cards here</body></html>") == ([], 0)


def test_parse_press_releases_skips_card_missing_an_expected_element():
    malformed_html = LISTING_HTML + """
<div class="blog-card__body">
  <p class="blog-card__date">October 1, 2026</p>
  <h2 class="blog-card__title">
    <a href="https://hammerspace.com/release-three/">Release Three Title</a>
  </h2>
</div>
"""
    releases, skipped = parse_press_releases(malformed_html)
    assert skipped == 1
    assert len(releases) == 2
    assert {r.url for r in releases} == {
        "https://hammerspace.com/release-one/",
        "https://hammerspace.com/release-two/",
    }


def test_parse_press_releases_skips_card_with_unexpected_date_format_and_warns(capsys):
    bad_html = LISTING_HTML.replace("December 1, 2026", "2026/12/01")

    releases, skipped = parse_press_releases(bad_html)

    assert skipped == 1
    assert [r.url for r in releases] == ["https://hammerspace.com/release-two/"]
    assert releases[0].date == "2026-11-23"
    out = capsys.readouterr().out
    assert "2026/12/01" in out
    assert "https://hammerspace.com/release-one/" in out


def test_parse_press_releases_accepts_abbreviated_month():
    abbreviated_html = LISTING_HTML.replace("December 1, 2026", "Dec 1, 2026").replace(
        "November 23, 2026", "Nov. 23, 2026"
    )

    releases, skipped = parse_press_releases(abbreviated_html)

    assert skipped == 0
    assert [r.date for r in releases] == ["2026-12-01", "2026-11-23"]


def test_parse_press_releases_skips_card_whose_link_has_no_href(capsys):
    no_href_html = LISTING_HTML.replace(
        '<a href="https://hammerspace.com/release-one/">Release One Title</a>',
        "<a>Release One Title</a>",
    )

    releases, skipped = parse_press_releases(no_href_html)

    assert skipped == 1
    assert [r.url for r in releases] == ["https://hammerspace.com/release-two/"]
    assert "Skipping" in capsys.readouterr().out


ARTICLE_HTML = """
<div class="hs-blog__content">
  <p>First paragraph.</p>
  <p>Second paragraph.</p>
</div>
"""


def test_parse_article_body_joins_paragraphs():
    assert parse_article_body(ARTICLE_HTML) == "First paragraph.\n\nSecond paragraph."


def test_parse_article_body_returns_empty_string_when_missing():
    assert parse_article_body("<html><body>nothing</body></html>") == ""


from unittest.mock import patch, MagicMock


def test_fetch_returns_response_text():
    with patch("src.scraper.requests.get") as mock_get:
        mock_get.return_value = MagicMock(status_code=200, text="<html>ok</html>")
        from src.scraper import fetch

        assert fetch("https://example.com") == "<html>ok</html>"
        mock_get.return_value.raise_for_status.assert_called_once()


def test_fetch_press_releases_parses_fetched_html():
    with patch("src.scraper.fetch", return_value=LISTING_HTML) as mock_fetch:
        from src.scraper import fetch_press_releases

        releases, skipped = fetch_press_releases("https://hammerspace.com/news-room/")
        mock_fetch.assert_called_once_with("https://hammerspace.com/news-room/")
        assert len(releases) == 2
        assert skipped == 0
