"""Manual smoke test for the Amazon vision scraper.

Runs a REAL search (Chrome + LM Studio required) and prints the extracted
products. Screenshots and a JSON log are written to SCREENSHOT_DIR.

Usage (from backend/):
    python test_scraper.py "quiet espresso grinder"
    python test_scraper.py "usb-c hub" --max 5 --show-browser

This file is not collected by pytest (unit tests live in tests/).
"""

from __future__ import annotations

import argparse
import logging
import os
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-test the Amazon vision scraper.")
    parser.add_argument("query", nargs="?", default="quiet espresso coffee grinder")
    parser.add_argument("--max", type=int, default=5, help="Maximum products to extract")
    parser.add_argument("--show-browser", action="store_true", help="Run Chrome with a visible window")
    args = parser.parse_args()

    if args.show_browser:
        os.environ["SCRAPING_HEADLESS"] = "false"
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    from app.tools.vision_scraper import ScraperError, VisionScraper

    try:
        result = VisionScraper().search_amazon(args.query, max_products=args.max)
    except ScraperError as exc:
        print(f"\nFAILED: {exc}")
        return 1

    print(f"\nMethod: {result.method}")
    print(f"Screenshot: {result.screenshot_path}")
    print(f"Log: {result.log_path}")
    if result.errors:
        print(f"Warnings: {result.errors}")
    print()
    for i, p in enumerate(result.products, 1):
        rating = f"{p.rating}★" if p.rating else "-"
        reviews = f"{p.review_count:,}" if p.review_count else "-"
        print(f"{i:>2}. {p.price_text:>10}  {rating:>5}  {reviews:>8} reviews  {p.name[:80]}")
        if p.purchase_link:
            print(f"    {p.purchase_link}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
