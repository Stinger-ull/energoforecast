"""Base scraper with retry logic, rate limiting, and logging."""

import time
import logging
from abc import ABC, abstractmethod
from typing import Any

import requests
from bs4 import BeautifulSoup

import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base class for all scrapers."""

    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(config.HEADERS)

    def fetch(self, url: str) -> BeautifulSoup:
        """Fetch a URL with retries and rate limiting."""
        for attempt in range(1, config.MAX_RETRIES + 1):
            try:
                logger.info("Fetching %s (attempt %d)", url, attempt)
                resp = self.session.get(url, timeout=config.REQUEST_TIMEOUT)
                resp.raise_for_status()
                time.sleep(config.REQUEST_DELAY)
                return BeautifulSoup(resp.text, "html.parser")
            except requests.RequestException as exc:
                logger.warning("Attempt %d failed: %s", attempt, exc)
                if attempt == config.MAX_RETRIES:
                    raise
                time.sleep(config.REQUEST_DELAY * attempt)
        raise RuntimeError("Unreachable")

    @abstractmethod
    def scrape(self) -> list[dict[str, Any]]:
        """Scrape data and return a list of dictionaries."""

    @abstractmethod
    def source_name(self) -> str:
        """Human-readable source name."""
