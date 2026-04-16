import re
import json
import logging
import asyncio
import urllib.parse

logger = logging.getLogger(__name__)

ZYTE_API_KEY = "сюди вставити"
BASE = "https://common-api.rozetka.com.ua/v1/api/catalog/search"
DETAILS = "https://common-api.rozetka.com.ua/v1/api/product/details"


async def search_rozetka(query: str) -> list[dict]:
    for attempt in range(3):
        try:
            results = await _search(query)
            if results:
                return results
            if attempt < 2:
                await asyncio.sleep(1)
        except Exception as e:
            logger.error(f"Rozetka спроба {attempt+1}: {e}")
            if attempt < 2:
                await asyncio.sleep(1)
    logger.info(f"Rozetka: 0 результатів для '{query}'")
    return []


async def _search(query: str) -> list[dict]:
    import aiohttp
    import base64

    q = urllib.parse.quote(query)
    auth = base64.b64encode(f"{ZYTE_API_KEY}:".encode()).decode()
    zyte_headers = {
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/json",
    }

    async def zyte_get(url):
        payload = {
            "url": url,
            "httpResponseBody": True,
            "httpResponseHeaders": True,
            "customHttpRequestHeaders": [
                {"name": "Accept", "value": "application/json, text/plain, */*"},
                {"name": "Accept-Language", "value": "uk-UA,uk;q=0.9"},
                {"name": "Origin", "value": "https://rozetka.com.ua"},
                {"name": "Referer", "value": "https://rozetka.com.ua/ua/search/?text=book"},
                {"name": "sec-fetch-dest", "value": "empty"},
                {"name": "sec-fetch-mode", "value": "cors"},
                {"name": "sec-fetch-site", "value": "same-site"},
            ],
            "geolocation": "UA",
        }
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post("https://api.zyte.com/v1/extract", json=payload, headers=zyte_headers) as r:
                if r.status != 200:
                    return None
                d = await r.json(content_type=None)
                b64 = d.get("httpResponseBody", "")
                if not b64:
                    return None
                raw = base64.b64decode(b64).decode("utf-8", errors="ignore")
                try:
                    return json.loads(raw)
                except:
                    return None

    # Запит 1
    d1 = await zyte_get(f"{BASE}?country=UA&lang=ua&sort=cheap&text={q}&page=1&category_id=538")
    if not d1:
        return []

    goods = d1.get("data", {}).get("goods", [])

    if not goods:
        nav = d1.get("data", {}).get("meta", {}).get("navigateTo", {}).get("query", {})
        section_id = nav.get("section_id", "")
        redirected = nav.get("redirected", "1")

        if section_id:
            d2 = await zyte_get(
                f"{BASE}?country=UA&lang=ua&sort=cheap&text={q}&page=1&category_id=538"
                f"&section_id={section_id}&redirected={redirected}"
            )
            if d2:
                goods = d2.get("data", {}).get("goods", [])

    if not goods:
        return []

    ids = [str(g.get("id")) for g in goods if g.get("id")][:15]
    if not ids:
        return []

    d3 = await zyte_get(f"{DETAILS}?country=UA&lang=ua&ids={','.join(ids)}")
    if not d3:
        return []

    items = d3.get("data", [])
    if isinstance(items, dict):
        items = list(items.values())

    results = []
    words = [w.lower() for w in query.split() if len(w) > 2]
    for item in items:
        if not isinstance(item, dict):
            continue
        title = item.get("title", "") or item.get("name", "")
        price = item.get("price") or item.get("sell_price") or item.get("min_price")
        url = item.get("href") or item.get("url") or ""
        if not price or not url:
            continue
        try:
            price = int(float(str(price).replace(" ", "").replace(",", ".")))
        except:
            continue
        if price < 50 or price > 9999:
            continue

        # Фільтр категорії — тільки книги
        mpath = str(item.get("mpath", ""))
        category = item.get("category", {}) or {}
        root_cat = str(category.get("root_category_title", "")).lower()
        cat_title = str(category.get("title", "")).lower()

        is_book = (
            "538" in mpath or
            "книг" in root_cat or
            "книг" in cat_title or
            "офіс" in root_cat
        )
        if not is_book:
            continue

        # Релевантність
        title_lower = title.lower()
        matches = sum(1 for w in words if w in title_lower)
        if words and matches < max(1, len(words) // 2):
            continue

        results.append({
            "source": "Rozetka",
            "title": str(title)[:80],
            "price": price,
            "url": url,
        })

    logger.info(f"Rozetka: {len(results)} результатів для '{query}'")
    return results
