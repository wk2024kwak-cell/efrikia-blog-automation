from datetime import datetime

import requests
from bs4 import BeautifulSoup

from src.models import PressRelease

# "December 1, 2026", "Dec 1, 2026", "Dec. 1, 2026"
_DATE_FORMATS = ("%B %d, %Y", "%b %d, %Y")


def _parse_date(date_text: str) -> str | None:
    normalized = date_text.replace(".", "")
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(normalized, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def parse_press_releases(html: str) -> tuple[list[PressRelease], int]:
    """Return the parsed releases and how many cards were skipped as unparseable."""
    soup = BeautifulSoup(html, "html.parser")
    releases = []
    skipped = 0
    for card in soup.select(".blog-card__body"):
        date_el = card.select_one(".blog-card__date")
        link_el = card.select_one(".blog-card__title a")
        excerpt_el = card.select_one(".blog-card__excerpt")
        if date_el is None or link_el is None or excerpt_el is None or not link_el.get("href"):
            print("Skipping press release card missing an expected element")
            skipped += 1
            continue
        date_text = date_el.get_text(strip=True)
        date_iso = _parse_date(date_text)
        if date_iso is None:
            print(
                f"Skipping press release card with unrecognized date {date_text!r}: "
                f"{link_el['href']}"
            )
            skipped += 1
            continue
        releases.append(
            PressRelease(
                title=link_el.get_text(strip=True),
                url=link_el["href"],
                date=date_iso,
                excerpt=excerpt_el.get_text(strip=True),
            )
        )
    return releases, skipped


def parse_article_body(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one(".hs-blog__content")
    if container is None:
        return ""
    paragraphs = [p.get_text(strip=True) for p in container.find_all("p")]
    return "\n\n".join(paragraphs)


def fetch(url: str) -> str:
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.text


def fetch_press_releases(
    listing_url: str = "https://hammerspace.com/news-room/",
) -> tuple[list[PressRelease], int]:
    return parse_press_releases(fetch(listing_url))
