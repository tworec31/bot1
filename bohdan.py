import re
import logging
import urllib.parse
from bs4 import BeautifulSoup
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)

BASE = "https://bohdan-books.com"


async def search_bohdan(query: str) -> list[dict]:
    q = urllib.parse.quote(query.encode('windows-1251'))
    html = await fetch_html(f"{BASE}/search/index.php?q={q}")
    if not html:
        return []

    results = _parse(html)
    logger.info(f"Богдан: {len(results)} результатів для '{query}'")
    return results


def _parse(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    results = []

    try:
        items = soup.find_all("div", class_="search-page-collection-item")
        for item in items[:10]:
            name_el = item.find("a", class_="search-page-collection-item-name")
            price_el = item.find("div", class_="search-page-collection-item-price-curent-value")

            if not name_el:
                continue

            title = name_el.get_text(strip=True)
            href = name_el.get("href", "")
            price = _parse_price(price_el.get_text() if price_el else "")

            if not price or not href:
                continue

            if not href.startswith("http"):
                href = BASE + href

            results.append({
                "source": "Богдан",
                "title": title[:80],
                "price": price,
                "url": href,
            })
    except Exception as e:
        logger.error(f"Богдан parse error: {e}")

    return results


def _parse_price(text: str) -> int | None:
    text = text.replace("\xa0", " ").replace("грн", "").replace("₴", "").replace(".", "").replace(",", "")
    match = re.search(r"\b(\d{2,4})\b", text)
    if match:
        p = int(match.group(1))
        if 50 <= p <= 9999:
            return p
    return None
