import re
import logging
import urllib.parse
from bs4 import BeautifulSoup
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)


async def search_bookclub(query: str) -> list[dict]:
    q = urllib.parse.quote(query)
    html = await fetch_html(f"https://bookclub.ua/catalog/search/?q={q}")
    if not html:
        return []
    results = []
    try:
        soup = BeautifulSoup(html, "html.parser")
        items = (
            soup.select(".product-item")
            or soup.select("[class*='catalog-item']")
            or soup.select("[class*='product-card']")
        )
        for item in items[:10]:
            title_el = item.select_one("[class*='title'], [class*='name'], h2, h3, h4")
            title = title_el.get_text(strip=True) if title_el else ""
            price_el = item.select_one("[class*='price'], [class*='cost']")
            price = _parse_price(price_el.get_text() if price_el else "")
            link_el = item.select_one("a[href]")
            href = link_el["href"] if link_el else ""
            if href and not href.startswith("http"):
                href = "https://bookclub.ua" + href
            if price and href:
                results.append({"source": "BookClub", "title": title[:80], "price": price, "url": href})
    except Exception as e:
        logger.error(f"BookClub parse error: {e}")
    logger.info(f"BookClub: {len(results)} результатів для '{query}'")
    return results


def _parse_price(text: str) -> int | None:
    text = text.replace("\xa0", " ").replace("грн", "").replace("₴", "")
    match = re.search(r"\b(\d{2,4})\b", text)
    if match:
        p = int(match.group(1))
        if 50 <= p <= 9999:
            return p
    return None
