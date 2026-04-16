import re
import logging
import urllib.parse
from bs4 import BeautifulSoup
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)

BASE = "https://vivat.com.ua"


async def search_vivat(query: str) -> list[dict]:
    q = urllib.parse.quote(query)
    html = await fetch_html(f"{BASE}/?s={q}")
    if not html:
        return []

    results = _parse(html)
    logger.info(f"Vivat: {len(results)} результатів для '{query}'")
    return results


def _parse(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    results = []
    try:
        items = (
            soup.select(".product-item")
            or soup.select("[class*='product-item']")
            or soup.select("[class*='product_item']")
            or soup.select(".item.product")
            or soup.select("li.product")
        )
        for item in items[:10]:
            # Назва
            title_el = item.select_one(
                ".product-item-name, .product-item-link, "
                "[class*='product-name'], [class*='product_name'], h2, h3, h4"
            )
            title = title_el.get_text(strip=True) if title_el else ""

            # Ціна
            price_el = item.select_one(
                ".price, [class*='price'], .special-price, "
                "[data-price-type='finalPrice'], [class*='final-price']"
            )
            price = _parse_price(price_el.get_text() if price_el else "")

            # Посилання
            link_el = item.select_one("a[href]")
            href = link_el["href"] if link_el else ""
            if href and not href.startswith("http"):
                href = BASE + "/" + href.lstrip("/")

            if price and href:
                results.append({
                    "source": "Vivat",
                    "title": title[:80],
                    "price": price,
                    "url": href,
                })
    except Exception as e:
        logger.error(f"Vivat parse error: {e}")
    return results


def _parse_price(text: str) -> int | None:
    text = text.replace("\xa0", " ").replace("грн", "").replace("₴", "")
    match = re.search(r"\b(\d{2,4})\b", text)
    if match:
        p = int(match.group(1))
        if 50 <= p <= 9999:
            return p
    return None
