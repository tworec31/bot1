import re
import json
import logging
import urllib.parse
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)

BASE = "https://laboratory.ua"


async def search_laboratory(query: str) -> list[dict]:
    q = urllib.parse.quote(query)
    html = await fetch_html(f"{BASE}/search?keyword={q}")
    if not html:
        return []

    results = _parse(html, query)
    logger.info(f"Laboratory: {len(results)} результатів для '{query}'")
    return results


def _parse(html: str, query: str) -> list[dict]:
    results = []
    try:
        match = re.search(r'window\.autocomplete\s*=\s*(\[.*?\]);', html, re.DOTALL)
        if not match:
            logger.warning("Laboratory: window.autocomplete не знайдено")
            return []

        items = json.loads(match.group(1))

        # Слова запиту для фільтрації (мін 3 символи)
        words = [w.lower() for w in query.split() if len(w) >= 3]

        for item in items:
            if item.get("type") != "product":
                continue

            data = item.get("data", {})
            title = data.get("name") or item.get("value", "")
            title_lower = title.lower()

            # Фільтр релевантності — хоча б половина слів запиту в назві
            if words:
                matches = sum(1 for w in words if w in title_lower)
                if matches < max(1, len(words) // 2):
                    continue

            url = data.get("url", "")
            if url and not url.startswith("http"):
                url = BASE + "/" + url.lstrip("/")

            price_raw = str(item.get("price", "")).replace(",", ".").replace(" ", "")
            try:
                price = int(float(price_raw))
            except:
                continue

            if price < 50 or price > 9999 or not url:
                continue

            results.append({
                "source": "Laboratory",
                "title": str(title)[:80],
                "price": price,
                "url": url,
            })

    except Exception as e:
        logger.error(f"Laboratory parse error: {e}")

    return results
