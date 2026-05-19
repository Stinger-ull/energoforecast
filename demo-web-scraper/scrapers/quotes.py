"""Scraper for quotes.toscrape.com — a demo quotes site."""

from typing import Any
from scrapers.base import BaseScraper, logger

BASE_URL = "https://quotes.toscrape.com"


class QuotesScraper(BaseScraper):
    """Scrape quotes: text, author, tags."""

    def source_name(self) -> str:
        return "Quotes to Scrape"

    def scrape(self, max_pages: int = 5) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []

        for page in range(1, max_pages + 1):
            url = f"{BASE_URL}/page/{page}/"
            try:
                soup = self.fetch(url)
            except Exception:
                logger.warning("Stopping at page %d.", page)
                break

            quotes = soup.select("div.quote")
            if not quotes:
                break

            for quote in quotes:
                text_tag = quote.select_one("span.text")
                text = text_tag.text.strip().strip("\u201c\u201d") if text_tag else "N/A"

                author_tag = quote.select_one("small.author")
                author = author_tag.text.strip() if author_tag else "N/A"

                tag_elements = quote.select("a.tag")
                tags = ", ".join(t.text.strip() for t in tag_elements)

                results.append({
                    "quote": text,
                    "author": author,
                    "tags": tags,
                })

            logger.info("Page %d: scraped %d quotes so far.", page, len(results))

        return results
