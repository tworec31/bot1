import re
import logging
import urllib.parse
import aiohttp
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BASE = "https://detmir.com.ua"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://detmir.com.ua/",
}


async def search_detmir(query: str) -> list[dict]:
    # Детмір не віддає результати пошуку через звичайний GET —
    # сайт показує новинки замість пошуку.
    # Використовуємо їх JSON API для пошуку товарів.
    q = urllib.parse.quote(query)
    # Пробуємо JSON API endpoint
    api_url = f"{BASE}/api/catalog/products/?query={q}&limit=24"

    logger.info(f"Detmir: API запит для '{query}'")

    try:
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout, headers=HEADERS) as session:
            # Спочатку головна для кукі
            async with session.get(BASE) as r:
                pass

            # Пробуємо JSON API
            async with session.get(api_url) as r:
                logger.info(f"Detmir API статус: {r.status}, content-type: {r.content_type}")
                if r.status == 200 and "json" in r.content_type:
                    data = await r.json(content_type=None)
                    return _parse_json(data, query)

            # Якщо API не спрацював — пробуємо HTML з правильним пошуковим URL
            search_url = f"{BASE}/search/?query={q}&sort=relevant"
            async with session.get(search_url) as r:
                html = await r.text(encoding="utf-8", errors="ignore")
                logger.info(f"Detmir HTML: {len(html)} символів")

    except Exception as e:
        logger.warning(f"Detmir fetch error: {e}")
        return []

    return _parse_html(html, query)


def _parse_json(data: dict, query: str) -> list[dict]:
    words = [w.lower() for w in query.split() if len(w) >= 4]
    try:
        products = data.get("results", data.get("products", data.get("items", [])))
        logger.info(f"Detmir JSON: {len(products)} товарів")
        candidates = []
        min_score = max(1, int(len(words) * 0.8))
        for p in products:
            title = p.get("name", "") or p.get("title", "")
            if not title:
                continue
            score = sum(1 for w in words if w in title.lower())
            if score < min_score:
                continue
            price_raw = p.get("price", p.get("min_price", 0))
            price = _parse_price(str(price_raw))
            if not price:
                continue
            url = p.get("url", p.get("link", ""))
            if url and not url.startswith("http"):
                url = BASE + url
            candidates.append({"source": "Detmir", "title": title[:80], "price": price, "url": url})
        if not candidates:
            return []
        return [min(candidates, key=lambda x: x["price"])]
    except Exception as e:
        logger.error(f"Detmir JSON parse error: {e}")
        return []


def _parse_html(html: str, query: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    words = [w.lower() for w in query.split() if len(w) >= 4]

    try:
        items = soup.select("div.product.flexdiscount-product-wrap")
        logger.info(f"Detmir HTML: {len(items)} карточок")

        if not items:
            logger.warning(f"Detmir: жодної карточки. Preview: {html[:400]}")
            return []

        candidates = []
        min_score = max(1, int(len(words) * 0.8))

        for item in items:
            link_el = item.select_one("a[href*='/product/']")
            if not link_el:
                continue
            title = link_el.get("title", "") or link_el.get_text(strip=True)
            if not title:
                continue

            score = sum(1 for w in words if w in title.lower())
            if score < min_score:
                continue

            price = _parse_price(item.get("data-price", ""))
            if not price:
                price_el = item.select_one("span.price-new, span.price.price-new")
                price = _parse_price(price_el.get_text() if price_el else "")
            if not price:
                continue

            href = link_el["href"]
            if not href.startswith("http"):
                href = BASE + href

            candidates.append({"source": "Detmir", "title": title[:80], "price": price, "url": href})

        if not candidates:
            logger.warning(f"Detmir: {len(items)} карточок але жодна не пройшла фільтр")
            return []

        return [min(candidates, key=lambda x: x["price"])]

    except Exception as e:
        logger.error(f"Detmir HTML parse error: {e}")
        return []


def _parse_price(text: str) -> int | None:
    text = (
        str(text)
        .replace("\xa0", " ")
        .replace("\u202f", " ")
        .replace("грн", "")
        .replace("₴", "")
        .strip()
    )
    try:
        val = float(text.replace(",", ".").replace(" ", ""))
        p = int(val)
        if 50 <= p <= 50000:
            return p
    except ValueError:
        pass
    match = re.search(r"\b(\d{2,5})\b", text)
    if match:
        p = int(match.group(1))
        if 50 <= p <= 50000:
            return p
    return None
