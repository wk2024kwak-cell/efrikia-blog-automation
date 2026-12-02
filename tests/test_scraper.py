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
    releases = parse_press_releases(LISTING_HTML)
    assert len(releases) == 2
    assert releases[0].title == "Release One Title"
    assert releases[0].url == "https://hammerspace.com/release-one/"
    assert releases[0].date == "2026-12-01"
    assert releases[0].excerpt == "Excerpt one."
    assert releases[1].date == "2026-11-23"


def test_parse_press_releases_returns_empty_list_when_no_cards():
    assert parse_press_releases("<html><body>no cards here</body></html>") == []


def test_parse_press_releases_skips_card_missing_an_expected_element():
    malformed_html = LISTING_HTML + """
<div class="blog-card__body">
  <p class="blog-card__date">October 1, 2026</p>
  <h2 class="blog-card__title">
    <a href="https://hammerspace.com/release-three/">Release Three Title</a>
  </h2>
</div>
"""
    releases = parse_press_releases(malformed_html)
    assert len(releases) == 2
    assert {r.url for r in releases} == {
        "https://hammerspace.com/release-one/",
        "https://hammerspace.com/release-two/",
    }


def test_parse_press_releases_raises_on_unexpected_date_format():
    bad_html = LISTING_HTML.replace("December 1, 2026", "2026/12/01")
    import pytest

    with pytest.raises(ValueError):
        parse_press_releases(bad_html)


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

        releases = fetch_press_releases("https://hammerspace.com/news-room/")
        mock_fetch.assert_called_once_with("https://hammerspace.com/news-room/")
        assert len(releases) == 2
