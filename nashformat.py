import re
import logging
import urllib.parse
from bs4 import BeautifulSoup
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)


async def search_nashformat(query: str) -> list[dict]:
    q = urllib.parse.quote(query)
    html = await fetch_html(f"https://nashformat.ua/search?keyword={q}")
    if not html:
        return []
    results = []
    try:
        soup = BeautifulSoup(html, "html.parser")
        items = soup.select(".product_item, .product-item, [class*='product_item']")
        for item in items[:10]:
            title_el = item.select_one("[class*='title'], [class*='name'], h3, h4")
            title = title_el.get_text(strip=True) if title_el else ""
            price_el = item.select_one(".cost-block, .cost-count, [class*='price'], [class*='cost']")
            price = _parse_price(price_el.get_text() if price_el else "")
            link_el = item.select_one("a[href]")
            href = link_el["href"] if link_el else ""
            # ФІКС: додаємо домен якщо його немає
            if href and not href.startswith("http"):
                href = "https://nashformat.ua/" + href.lstrip("/")
            if price and href:
                results.append({"source": "NashFormat", "title": title[:80], "price": price, "url": href})
    except Exception as e:
        logger.error(f"NashFormat parse error: {e}")
    logger.info(f"NashFormat: {len(results)} результатів для '{query}'")
    return results


def _parse_price(text: str) -> int | None:
    text = text.replace("\xa0", " ").replace("грн", "").replace("₴", "")
    match = re.search(r"\b(\d{2,4})\b", text)
    if match:
        p = int(match.group(1))
        if 50 <= p <= 9999:
            return p
    return None
