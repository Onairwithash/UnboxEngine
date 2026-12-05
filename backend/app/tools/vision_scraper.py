"""Amazon product scraper that combines Selenium navigation with Vision AI.

Pipeline for one search
-----------------------
1. Start Chrome (local, or a remote Selenium Grid when ``SELENIUM_REMOTE_URL`` is set)
   with a realistic configuration: rotated user agent, automation banner disabled,
   ``navigator.webdriver`` masked.
2. Open the Amazon homepage, dismiss location / cookie popups, type the query
   into the search box with variable keystroke timing and submit it.
3. Scroll the results like a reader would, pausing between scrolls.
4. Capture a full-viewport screenshot and send it to the local vision model,
   which returns structured JSON (name, price, rating, review count ...).
5. Read the result cards from the DOM to obtain the data a screenshot cannot
   contain (product URL, image URL) and as a fallback if vision fails.
6. Merge both sources, save a timestamped screenshot + JSON log for debugging
   (``amazon_{query}_{timestamp}.png``) and return :class:`RawProduct` objects.

Note: scraping must respect Amazon's terms of service and robots rules. Delays
between actions are deliberately conservative; this tool is meant for
low-volume personal research, not bulk collection.
"""

from __future__ import annotations

import io
import json
import logging
import random
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import quote_plus, urljoin

from app.config import Settings, get_settings
from app.models import RawProduct
from app.tools.json_utils import format_price, parse_float, parse_int, parse_price

logger = logging.getLogger(__name__)

AMAZON_BASE_URL = "https://www.amazon.com"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
]

WINDOW_SIZES = [(1920, 1080), (1680, 1050), (1600, 900), (1536, 864), (1440, 900)]

VISION_SYSTEM_PROMPT = (
    "You are a precise data-extraction engine. You read screenshots of e-commerce "
    "search result pages and output only valid JSON. Never invent products that are "
    "not visible. If a field is not visible, use null."
)

VISION_PROMPT = """Extract every product listing visible in this Amazon search results screenshot.

Return ONLY a JSON object of this exact shape:
{{
  "products": [
    {{
      "name": "full product title as shown",
      "price": "price as shown, e.g. $129.99, or null",
      "rating": 4.5,
      "review_count": 1234,
      "sponsored": false
    }}
  ]
}}

Rules:
- Include at most {max_products} products, in on-screen order (top-left first).
- "rating" is the star rating out of 5 (number or null).
- "review_count" is the number of ratings shown next to the stars (integer or null).
- "sponsored" is true if the listing is labelled Sponsored.
- Do not include navigation banners, ads for unrelated categories or text outside product cards.
The user searched for: "{query}"."""

# Popup / consent buttons that can block the search box.
POPUP_SELECTORS = [
    "input[data-action-type='DISMISS']",
    "#sp-cc-rejectall-link",
    "#sp-cc-accept",
    "span.a-button-close",
    "button[data-action='a-popover-close']",
]

SEARCH_BOX_SELECTORS = ["#twotabsearchtextbox", "input[name='field-keywords']"]
RESULT_CARD_SELECTOR = "div[data-component-type='s-search-result']"


class ScraperError(RuntimeError):
    """Raised when a scrape cannot produce any products."""


@dataclass
class ScrapeResult:
    query: str
    products: list[RawProduct] = field(default_factory=list)
    screenshot_path: Optional[str] = None
    log_path: Optional[str] = None
    method: str = "none"  # "vision+dom", "vision", "dom"
    errors: list[str] = field(default_factory=list)


def _slugify(text: str, limit: int = 40) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_").lower()
    return slug[:limit] or "query"


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower()[:120], b.lower()[:120]).ratio()


class VisionScraper:
    """Search Amazon and extract products using screenshots + a vision model.

    ``driver_factory`` and ``vision_client`` are injectable so the class can be
    unit-tested without a browser or LM Studio.
    """

    def __init__(
        self,
        settings: Optional[Settings] = None,
        *,
        driver_factory: Optional[Callable[[], Any]] = None,
        vision_client: Any = None,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.settings = settings or get_settings()
        self._driver_factory = driver_factory or self._create_driver
        self._vision_client = vision_client
        self._sleep = sleep

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def search_amazon(
        self,
        query: str,
        max_products: Optional[int] = None,
        on_stage: Optional[Callable[[str], None]] = None,
    ) -> ScrapeResult:
        """Search Amazon for ``query``. ``on_stage("vision")`` fires before vision analysis."""
        max_products = max_products or self.settings.scraping_max_products
        result = ScrapeResult(query=query)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        driver = None
        screenshot_png: Optional[bytes] = None

        try:
            driver = self._driver_factory()
            self._navigate_and_search(driver, query)
            self._human_scroll(driver)
            screenshot_png = self._capture_screenshot(driver)

            if on_stage:
                on_stage("vision")
            vision_products: list[dict] = []
            try:
                vision_products = self._extract_with_vision(screenshot_png, query, max_products)
            except Exception as exc:  # vision is best-effort; DOM is the fallback
                logger.warning("Vision extraction failed: %s", exc)
                result.errors.append(f"vision: {exc}")

            dom_products: list[dict] = []
            try:
                dom_products = self._extract_from_dom(driver, max_products)
            except Exception as exc:
                logger.warning("DOM extraction failed: %s", exc)
                result.errors.append(f"dom: {exc}")

            result.products, result.method = self._merge(vision_products, dom_products, max_products)
        except Exception as exc:
            logger.exception("Amazon scrape failed for %r", query)
            result.errors.append(f"scrape: {exc}")
            if driver is not None and screenshot_png is None:
                try:
                    screenshot_png = self._capture_screenshot(driver)
                except Exception:
                    pass
        finally:
            if self.settings.save_screenshots:
                self._save_debug_artifacts(result, screenshot_png, timestamp)
            if driver is not None:
                try:
                    driver.quit()
                except Exception:
                    pass

        if not result.products:
            raise ScraperError(
                "No products could be extracted from Amazon. "
                + ("; ".join(result.errors) if result.errors else "The results page was empty.")
            )
        return result

    # ------------------------------------------------------------------ #
    # Browser setup
    # ------------------------------------------------------------------ #
    def _create_driver(self):  # pragma: no cover - requires a real browser
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service

        s = self.settings
        width, height = random.choice(WINDOW_SIZES)
        options = Options()
        if s.scraping_headless:
            options.add_argument("--headless=new")
        options.add_argument(f"--window-size={width},{height}")
        options.add_argument(f"--user-agent={random.choice(USER_AGENTS)}")
        options.add_argument("--lang=en-US")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option("useAutomationExtension", False)

        if s.selenium_remote_url:
            driver = webdriver.Remote(command_executor=s.selenium_remote_url, options=options)
        else:
            if s.chrome_driver_path:
                service = Service(executable_path=s.chrome_driver_path)
            else:
                try:
                    from webdriver_manager.chrome import ChromeDriverManager

                    service = Service(ChromeDriverManager().install())
                except Exception:
                    service = Service()  # fall back to Selenium Manager
            driver = webdriver.Chrome(service=service, options=options)

        driver.set_page_load_timeout(s.scraping_page_timeout)
        try:
            driver.execute_cdp_cmd(
                "Page.addScriptToEvaluateOnNewDocument",
                {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"},
            )
        except Exception:
            pass  # remote drivers may not expose CDP
        return driver

    # ------------------------------------------------------------------ #
    # Human-like behaviour
    # ------------------------------------------------------------------ #
    def _pause(self, scale: float = 1.0) -> None:
        lo, hi = self.settings.scraping_delay_min, self.settings.scraping_delay_max
        self._sleep(random.uniform(lo, max(lo, hi)) * scale)

    def _human_type(self, element, text: str) -> None:
        for ch in text:
            element.send_keys(ch)
            delay = random.uniform(0.05, 0.18)
            if ch == " ":
                delay += random.uniform(0.05, 0.15)
            self._sleep(delay)

    def _human_scroll(self, driver) -> None:
        for _ in range(random.randint(2, 4)):
            driver.execute_script("window.scrollBy(0, arguments[0]);", random.randint(250, 550))
            self._pause(0.4)
        driver.execute_script("window.scrollTo(0, 0);")
        self._pause(0.3)

    def _dismiss_popups(self, driver) -> None:
        from selenium.webdriver.common.by import By

        for selector in POPUP_SELECTORS:
            try:
                for el in driver.find_elements(By.CSS_SELECTOR, selector):
                    if el.is_displayed():
                        el.click()
                        self._pause(0.2)
            except Exception:
                continue

    def _navigate_and_search(self, driver, query: str) -> None:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.common.keys import Keys
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.support.ui import WebDriverWait

        wait = WebDriverWait(driver, self.settings.scraping_page_timeout)

        driver.get(AMAZON_BASE_URL)
        self._pause()
        self._dismiss_popups(driver)

        search_box = None
        for selector in SEARCH_BOX_SELECTORS:
            try:
                search_box = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                break
            except Exception:
                continue

        if search_box is not None:
            search_box.click()
            self._pause(0.3)
            search_box.clear()
            self._human_type(search_box, query)
            self._pause(0.4)
            search_box.send_keys(Keys.RETURN)
        else:
            # Homepage variant without a search box (e.g. interstitial): go direct.
            logger.info("Search box not found; navigating to results URL directly")
            driver.get(f"{AMAZON_BASE_URL}/s?k={quote_plus(query)}")

        try:
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, RESULT_CARD_SELECTOR)))
        except Exception as exc:
            raise ScraperError(
                "Amazon results did not load (possibly a CAPTCHA or layout change). "
                "Check the saved screenshot."
            ) from exc
        self._pause()
        self._dismiss_popups(driver)

    # ------------------------------------------------------------------ #
    # Extraction
    # ------------------------------------------------------------------ #
    def _capture_screenshot(self, driver) -> bytes:
        png = driver.get_screenshot_as_png()
        # Downscale very large screenshots so local vision models stay fast.
        try:
            from PIL import Image

            image = Image.open(io.BytesIO(png))
            if image.width > 1600:
                ratio = 1600 / image.width
                image = image.resize((1600, int(image.height * ratio)))
                buf = io.BytesIO()
                image.save(buf, format="PNG", optimize=True)
                png = buf.getvalue()
        except Exception:
            pass
        return png

    def _get_vision_client(self):
        if self._vision_client is None:
            from app.agents.local_llm_client import get_vision_client

            self._vision_client = get_vision_client()
        return self._vision_client

    def _extract_with_vision(self, screenshot_png: bytes, query: str, max_products: int) -> list[dict]:
        client = self._get_vision_client()
        data = client.vision_json(
            VISION_PROMPT.format(query=query.replace('"', "'"), max_products=max_products),
            screenshot_png,
            system_prompt=VISION_SYSTEM_PROMPT,
        )
        items = data.get("products", []) if isinstance(data, dict) else data
        if not isinstance(items, list):
            return []
        products = []
        for item in items:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name") or "").strip()
            if not name:
                continue
            products.append(
                {
                    "name": name,
                    "price": parse_price(item.get("price")),
                    "rating": parse_float(item.get("rating")),
                    "review_count": parse_int(item.get("review_count")),
                    "sponsored": bool(item.get("sponsored", False)),
                }
            )
        return products[:max_products]

    def _extract_from_dom(self, driver, max_products: int) -> list[dict]:
        from selenium.webdriver.common.by import By

        def text_of(card, selector: str) -> str:
            try:
                return card.find_element(By.CSS_SELECTOR, selector).text.strip()
            except Exception:
                return ""

        def attr_of(card, selector: str, attr: str) -> str:
            try:
                return card.find_element(By.CSS_SELECTOR, selector).get_attribute(attr) or ""
            except Exception:
                return ""

        products = []
        for card in driver.find_elements(By.CSS_SELECTOR, RESULT_CARD_SELECTOR):
            name = text_of(card, "h2") or attr_of(card, "h2", "aria-label")
            if not name:
                continue
            asin = card.get_attribute("data-asin") or ""
            link = attr_of(card, "h2 a, a.a-link-normal.s-no-outline, a.a-link-normal", "href")
            if not link and asin:
                link = f"{AMAZON_BASE_URL}/dp/{asin}"
            link = urljoin(AMAZON_BASE_URL, link) if link else ""
            price_text = attr_of(card, "span.a-price span.a-offscreen", "textContent")
            rating_text = attr_of(card, "span.a-icon-alt", "textContent")
            reviews_text = attr_of(card, "span.a-size-base.s-underline-text", "textContent") or attr_of(
                card, "a[href*='customerReviews'] span", "textContent"
            )
            products.append(
                {
                    "name": name,
                    "asin": asin,
                    "purchase_link": link,
                    "image_url": attr_of(card, "img.s-image", "src"),
                    "price": parse_price(price_text),
                    "rating": parse_float(rating_text),
                    "review_count": parse_int(reviews_text),
                    "sponsored": "sponsored" in card.text.lower()[:200],
                }
            )
            if len(products) >= max_products * 2:
                break
        return products

    @staticmethod
    def _merge(vision: list[dict], dom: list[dict], max_products: int) -> tuple[list[RawProduct], str]:
        """Merge vision results (primary) with DOM data (links, images, gaps)."""
        merged: list[dict] = []
        used_dom: set[int] = set()

        if vision:
            for v in vision:
                best_idx, best_score = -1, 0.0
                for idx, d in enumerate(dom):
                    if idx in used_dom:
                        continue
                    score = _similar(v["name"], d["name"])
                    if score > best_score:
                        best_idx, best_score = idx, score
                item = dict(v)
                if best_idx >= 0 and best_score >= 0.45:
                    used_dom.add(best_idx)
                    d = dom[best_idx]
                    item["purchase_link"] = d.get("purchase_link", "")
                    item["image_url"] = d.get("image_url", "")
                    item["asin"] = d.get("asin", "")
                    item["name"] = d["name"] if len(d["name"]) > len(v["name"]) else v["name"]
                    for key in ("price", "rating", "review_count"):
                        if item.get(key) is None:
                            item[key] = d.get(key)
                merged.append(item)
            method = "vision+dom" if used_dom else "vision"
        else:
            merged = list(dom)
            method = "dom" if dom else "none"

        products = []
        for item in merged[:max_products]:
            products.append(
                RawProduct(
                    name=item["name"],
                    price=item.get("price"),
                    price_text=format_price(item.get("price")),
                    rating=item.get("rating"),
                    review_count=item.get("review_count"),
                    image_url=item.get("image_url", "") or "",
                    purchase_link=item.get("purchase_link", "") or "",
                    sponsored=bool(item.get("sponsored")),
                    extra={"asin": item.get("asin", "")},
                )
            )
        return products, method

    # ------------------------------------------------------------------ #
    # Debug artifacts
    # ------------------------------------------------------------------ #
    def _save_debug_artifacts(self, result: ScrapeResult, png: Optional[bytes], timestamp: str) -> None:
        try:
            directory = Path(self.settings.screenshot_dir)
            directory.mkdir(parents=True, exist_ok=True)
            stem = f"amazon_{_slugify(result.query)}_{timestamp}"
            if png:
                path = directory / f"{stem}.png"
                path.write_bytes(png)
                result.screenshot_path = str(path)
            log_path = directory / f"{stem}.json"
            log_path.write_text(
                json.dumps(
                    {
                        "query": result.query,
                        "timestamp": timestamp,
                        "method": result.method,
                        "errors": result.errors,
                        "screenshot": result.screenshot_path,
                        "products": [p.model_dump() for p in result.products],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            result.log_path = str(log_path)
        except Exception as exc:
            logger.warning("Could not save debug artifacts: %s", exc)
