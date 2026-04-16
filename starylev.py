import logging
import aiohttp

logger = logging.getLogger(__name__)

BASE = "https://starylev.com.ua"
API = "https://api-k8s.starylev.com.ua/api/v1.1/search/global"


async def search_starylev(query: str) -> list[dict]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": BASE,
        "Referer": BASE + "/",
    }
    body = {"search": query, "page": 1}

    try:
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post(API, json=body, headers=headers) as r:
                if r.status != 200:
                    logger.warning(f"Stary Lev API status {r.status}")
                    return []
                data = await r.json(content_type=None)
    except Exception as e:
        logger.error(f"Stary Lev error: {e}")
        return []

    books_count = data.get("books_count", 0)
    if not books_count:
        logger.info(f"Старий Лев: 0 результатів для '{query}'")
        return []

    items = data.get("data", [])
    words = [w.lower() for w in query.split() if len(w) >= 3]
    results = []

    for item in items:
        if not item.get("active"):
            continue

        title = item.get("name", "")
        price = item.get("price")
        slug = item.get("slug", "")

        if not price or not slug or not title:
            continue

        try:
            price = int(float(str(price)))
        except:
            continue

        if price < 50 or price > 9999:
            continue

        title_lower = title.lower()
        if words:
            matches = sum(1 for w in words if w in title_lower)
            if matches < max(1, len(words) // 2):
                continue

        url = f"{BASE}/book/{slug}"
        results.append({
            "source": "Старий Лев",
            "title": str(title)[:80],
            "price": price,
            "url": url,
        })

    logger.info(f"Старий Лев: {len(results)} результатів для '{query}'")
    return results
