import re
import logging
import urllib.parse
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)

BASE = "https://ksd.ua"


async def search_ksd(query: str) -> list[dict]:
    q = urllib.parse.quote(query)
    html = await fetch_html(f"{BASE}/search/text={q}")
    if not html:
        return []

    results = []
    try:
        chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', html, re.DOTALL)
        raw = ""
        for chunk in chunks:
            try:
                raw += chunk.encode().decode('unicode_escape')
            except:
                raw += chunk

        cost_positions = [(m.start(), int(m.group(1))) for m in re.finditer(r'"cost":(\d+)', raw)]

        seen_slugs = set()
        for pos, cost in cost_positions:
            if cost < 50 or cost > 9999:
                continue

            chunk = raw[max(0, pos-100):pos+2000]

            slug_m = re.search(r'"slug":"([^"]+)"', chunk)
            if not slug_m:
                continue
            slug = slug_m.group(1)

            if '-' not in slug and len(slug) < 10:
                continue

            if slug in seen_slugs:
                continue
            seen_slugs.add(slug)

            # Тип книги
            type_m = re.search(r'"type":"([^"]+)"', chunk)
            book_type = type_m.group(1) if type_m else "paper"
            if book_type == "ebook":
                continue

            # Фільтр "незабаром у продажу" — клас soon-available або текст
            if 'soon-available' in chunk:
                continue
            if 'soon_available' in chunk:
                continue

            # Назва
            title_m = re.search(r'"title":"([^"]+)"', chunk)
            title = title_m.group(1) if title_m else slug

            url = f"{BASE}/product/{slug}"
            results.append({
                "source": "KSD",
                "title": title[:80],
                "price": cost,
                "url": url,
            })

    except Exception as e:
        logger.error(f"KSD parse error: {e}")

    logger.info(f"KSD: {len(results)} results for '{query}'")
    return results
