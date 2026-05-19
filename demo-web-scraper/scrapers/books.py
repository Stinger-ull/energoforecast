"""Scraper for books.toscrape.com — a demo bookstore."""

from typing import Any
from scrapers.base import BaseScraper, logger

BASE_URL = "https://books.toscrape.com"

RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}


class BooksScraper(BaseScraper):
    """Scrape book listings: title, price, rating, availability."""

    def source_name(self) -> str:
        return "Books to Scrape"

    def scrape(self, max_pages: int = 5) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []

        for page in range(1, max_pages + 1):
            url = f"{BASE_URL}/catalogue/page-{page}.html"
            try:
                soup = self.fetch(url)
            except Exception:
                logger.warning("Stopping at page %d — no more pages.", page)
                break

            for article in soup.select("article.product_pod"):
                title_tag = article.select_one("h3 a")
                title = title_tag["title"] if title_tag else "N/A"

                price_tag = article.select_one("p.price_color")
                price = price_tag.text.strip() if price_tag else "N/A"

                rating_tag = article.select_one("p.star-rating")
                rating_class = rating_tag["class"][1] if rating_tag else "Zero"
                rating = RATING_MAP.get(rating_class, 0)

                avail_tag = article.select_one("p.instock")
                availability = avail_tag.text.strip() if avail_tag else "N/A"

                results.append({
                    "title": title,
                    "price": price,
                    "rating": rating,
                    "availability": availability,
                })

            logger.info("Page %d: scraped %d books so far.", page, len(results))

        return results
