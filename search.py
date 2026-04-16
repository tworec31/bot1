import asyncio
import logging
from parsers.rozetka import search_rozetka
from parsers.yakaboo import search_yakaboo
from parsers.nashformat import search_nashformat
from parsers.ksd import search_ksd
from parsers.vivat import search_vivat
from parsers.ranok import search_ranok
from parsers.starylev import search_starylev
from parsers.laboratory import search_laboratory
from parsers.bohdan import search_bohdan
from parsers.detmir import search_detmir

logger = logging.getLogger(__name__)

EBOOK_TITLE = [
    "електронн", "электронн", "цифров", "epub", "fb2", "mobi",
    "е-книг", "вишлю", "надішлю", "на email", "на пошту", "ebook",
    "завантажити", "скачати", "цифрова"
]
EBOOK_URL = ["/ebook", "-epub", "-fb2", "-mobi", "electronic", "e-book", "digital"]


def is_ebook(item: dict) -> bool:
    title = (item.get("title") or "").lower()
    url = (item.get("url") or "").lower()
    if any(w in title for w in EBOOK_TITLE):
        return True
    if any(w in url for w in EBOOK_URL):
        return True
    return False


def get_price(item: dict) -> float:
    try:
        return float(str(item.get("price", 999999)).replace(",", ".").replace(" ", ""))
    except:
        return 999999


async def search_all_sites(query: str) -> list[dict]:
    tasks = [
        search_rozetka(query),
        search_yakaboo(query),
        search_nashformat(query),
        search_ksd(query),
        search_vivat(query),
        search_ranok(query),
        search_starylev(query),
        search_laboratory(query),
        search_bohdan(query),
        search_detmir(query),
    ]

    raw_results = await asyncio.gather(*tasks, return_exceptions=True)

    all_results = []
    for i, res in enumerate(raw_results):
        if isinstance(res, Exception):
            logger.warning(f"Парсер {i} впав: {res}")
            continue
        all_results.extend(res)

    all_results = [r for r in all_results if not is_ebook(r)]

    best_per_site = {}
    for r in all_results:
        src = r["source"]
        if src not in best_per_site or get_price(r) < get_price(best_per_site[src]):
            best_per_site[src] = r

    sorted_results = sorted(best_per_site.values(), key=get_price)
    logger.info(f"'{query}': {len(sorted_results)} магазинів")
    return sorted_results
