import re
import json
import logging
import urllib.parse
from bs4 import BeautifulSoup
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)

BASE = "https://www.ranok.com.ua"


async def search_ranok(query: str) -> list[dict]:
    q = urllib.parse.quote(query)
    html = await fetch_html(f"{BASE}/search?q={q}")
    if not html:
        return []

    results = _parse(html, query)
    logger.info(f"Ranok: {len(results)} результатів для '{query}'")
    return results


def _parse(html: str, query: str) -> list[dict]:
    results = []
    try:
        m = re.search(r'window\.ecommerceProducts\s*=\s*(\{.*?\});\s*\n', html, re.DOTALL)
        if not m:
            m = re.search(r'window\.ecommerceProducts\s*=\s*(\{.*\})', html, re.DOTALL)
        if not m:
            logger.warning("Ranok: ecommerceProducts не знайдено")
            return []

        data = json.loads(m.group(1))
        products = data.get("search_products", {})

        # Посилання з HTML
        soup = BeautifulSoup(html, "html.parser")
        links = {}
        for a in soup.select("a.product__title[href]"):
            href = a["href"]
            id_m = re.search(r'-(\d+)\.html$', href)
            if id_m:
                links[id_m.group(1)] = href

        # Суворий фільтр — всі слова >= 3 символів мають бути в назві
        words = [w.lower() for w in query.split() if len(w) >= 3]

        for pid, p in products.items():
            title = p.get("item_name", "")
            price = p.get("price")
            if not price or not title:
                continue

            title_lower = title.lower()
            if words:
                matches = sum(1 for w in words if w in title_lower)
                if matches < len(words):
                    continue

            discount = p.get("discount", 0)
            final_price = int(price) - int(discount)
            if final_price < 50 or final_price > 9999:
                continue

            url = links.get(pid, "")
            if not url:
                continue
            if not url.startswith("http"):
                url = BASE + url

            results.append({
                "source": "Ranok",
                "title": str(title)[:80],
                "price": final_price,
                "url": url,
            })

    except Exception as e:
        logger.error(f"Ranok parse error: {e}")

    return results
