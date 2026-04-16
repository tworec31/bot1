import re
import logging
import urllib.parse
from bs4 import BeautifulSoup
from parsers.http_client import fetch_html

logger = logging.getLogger(__name__)

EBOOK_URL_SIGNS = ["/ebook", "-epub", "-fb2", "-mobi", "electronic", "e-book", "digital"]
EBOOK_TITLE_WORDS = ["електронн", "электронн", "цифров", "epub", "fb2", "mobi", "е-книг", "ebook"]


def is_ebook(title: str, url: str, card_text: str) -> bool:
    if any(w in title.lower() for w in EBOOK_TITLE_WORDS):
        return True
    if any(w in url.lower() for w in EBOOK_URL_SIGNS):
        return True
    # На скріншоті видно: під карткою написано "Електронна книга" — фільтруємо
    if "електронна книга" in card_text.lower():
        return True
    return False


async def search_yakaboo(query: str) -> list[dict]:
    # URL: /ua/search?q= з %20 (не +), як видно в адресному рядку
    q = urllib.parse.quote(query)
    for url in [
        f"https://www.yakaboo.ua/ua/search?q={q}",
        f"https://www.yakaboo.ua/ua/catalogsearch/result/?q={q}",
    ]:
        html = await fetch_html(url)
        if not html:
            continue
        results = _parse(html)
        if results:
            logger.info(f"Yakaboo: {len(results)} результатів для '{query}'")
            return results
    logger.info(f"Yakaboo: 0 результатів для '{query}'")
    return []


def _parse(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    results = []
    try:
        cards = soup.select(".category-card, [class*='category-card']")
        if not cards:
            cards = soup.select("li.product-item, [class*='product-item']")

        for card in cards[:20]:
            card_text = card.get_text()

            # Назва
            title_el = card.select_one(
                ".category-card__name, .ui-card-title, [class*='card__name'], [class*='card-name']"
            )
            title = title_el.get_text(strip=True) if title_el else ""

            # Посилання
            link_el = card.select_one("a[href]")
            href = link_el["href"] if link_el else ""
            if href and not href.startswith("http"):
                href = "https://www.yakaboo.ua" + href
            if not href:
                continue

            # Фільтр електронних книг — по URL, назві і тексту картки
            if is_ebook(title, href, card_text):
                logger.debug(f"Yakaboo skip ebook: {title[:40]}")
                continue

            # Ціна зі знижкою — клас "special-price" (з DevTools: class="product-price special-price")
            price = None
            special_el = card.select_one(".special-price, [class*='special-price']")
            if special_el:
                price = _extract_price(special_el.get_text())

            # Якщо знижки немає — звичайна ціна (клас "product-price" без "special")
            if not price:
                price_el = card.select_one("#product-price, .product-price")
                if price_el:
                    price = _extract_price(price_el.get_text())

            if not price:
                continue

            results.append({
                "source": "Yakaboo",
                "title": title[:80],
                "price": price,
                "url": href,
            })

    except Exception as e:
        logger.error(f"Yakaboo parse error: {e}")
    return results


def _extract_price(text: str) -> int | None:
    text = text.replace("\xa0", " ").replace("грн", "").replace("₴", "").strip()
    # Беремо перше число від 50 до 9999
    matches = re.findall(r"\b(\d{2,4})\b", text)
    for m in matches:
        p = int(m)
        if 50 <= p <= 9999:
            return p
    return None
