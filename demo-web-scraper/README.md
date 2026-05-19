# 🕷️ Universal Web Scraper — Portfolio Demo

A professional, production-ready web scraping toolkit built with Python. Demonstrates scraping from multiple sources with clean data export.

## Features

- **Multi-source scraping**: Books, quotes, job listings
- **Multiple export formats**: CSV, JSON, Excel
- **Rate limiting & politeness**: Respects robots.txt, configurable delays
- **Error handling**: Retry logic, timeout handling, logging
- **Clean architecture**: Modular, extensible, well-documented

## Quick Start

```bash
pip install -r requirements.txt
python scraper.py --source books --output data/books.csv --format csv
python scraper.py --source quotes --output data/quotes.json --format json
```

## Supported Sources

| Source | Description | Fields |
|--------|-------------|--------|
| `books` | Books from books.toscrape.com | title, price, rating, availability |
| `quotes` | Quotes from quotes.toscrape.com | text, author, tags |
| `jobs` | Job listings demo | title, company, location, salary |

## Project Structure

```
├── scraper.py          # Main entry point (CLI)
├── scrapers/
│   ├── base.py         # Base scraper class
│   ├── books.py        # Books scraper
│   └── quotes.py       # Quotes scraper
├── exporters/
│   └── exporter.py     # CSV/JSON/Excel export
├── config.py           # Configuration
├── requirements.txt    # Dependencies
└── data/               # Output directory
```

## Customization

Easily extendable — create a new scraper by inheriting from `BaseScraper`:

```python
from scrapers.base import BaseScraper

class MyScraper(BaseScraper):
    def scrape(self, url):
        # Your scraping logic here
        pass
```

## Tech Stack

- Python 3.10+
- BeautifulSoup4
- Requests
- pandas
- Rich (for CLI output)

## Author

**NurDev** — Python Developer | Web Scraping & Automation Expert
