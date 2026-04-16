import re
import json
import logging
import urllib.parse
import aiohttp
import base64

logger = logging.getLogger(__name__)

ZYTE_API_KEY = "сюди вставити"


async def search_olx(query: str) -> list[dict]:
    q_enc = urllib.parse.quote(query)

    # Тільки encoded URL — кирилиця в URL ламає OLX
    for url in [
        f"https://www.olx.ua/uk/list/q-{q_enc}/?search[category_id]=1081",
        f"https://www.olx.ua/uk/knigi-zhurnaly-cd-dvd/?search[description]=1&q={q_enc}",
    ]:
        html = await _fetch_via_zyte(url)
        if not html:
            continue
        results = _parse_next_data(html)
        if results:
            logger.info(f"OLX: {len(results)} результатів для '{query}'")
            return results

    logger.info(f"OLX: 0 результатів для '{query}'")
    return []


async def _fetch_via_zyte(url: str) -> str | None:
    auth = base64.b64encode(f"{ZYTE_API_KEY}:".encode()).decode()
    headers = {
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/json",
    }
    payload = {
        "url": url,
        "httpResponseBody": True,
        "customHttpRequestHeaders": [
            {"name": "Accept-Language", "value": "uk-UA,uk;q=0.9"},
            {"name": "Accept", "value": "text/html,application/xhtml+xml,*/*;q=0.8"},
        ],
        "geolocation": "UA",
    }
    try:
        timeout = aiohttp.ClientTimeout(total=30)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.post("https://api.zyte.com/v1/extract", json=payload, headers=headers) as r:
                if r.status != 200:
                    logger.warning(f"Zyte OLX status {r.status} для {url}")
                    return None
                d = await r.json(content_type=None)
                b64 = d.get("httpResponseBody", "")
                if not b64:
                    return None
                return base64.b64decode(b64).decode("utf-8", errors="ignore")
    except Exception as e:
        logger.error(f"OLX Zyte error: {e}")
        return None


def _parse_next_data(html: str) -> list[dict]:
    results = []
    try:
        match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL)
        if not match:
            logger.warning("OLX: __NEXT_DATA__ не знайдено")
            return []

        data = json.loads(match.group(1))

        page_props = data.get("props", {}).get("pageProps", {})
        ads = (
            page_props.get("ads")
            or page_props.get("listing", {}).get("ads")
            or page_props.get("initialState", {}).get("listing", {}).get("ads")
            or page_props.get("initialState", {}).get("ads", {}).get("ads")
            or []
        )

        for ad in ads[:15]:
            title = ad.get("title", "")

            price_raw = ad.get("price") or {}
            if isinstance(price_raw, dict):
                price_val = (
                    price_raw.get("value")
                    or price_raw.get("regularPrice", {}).get("value", "")
                )
            else:
                price_val = price_raw

            price = _parse_price(str(price_val))
            if not price:
                continue

            url = ad.get("url") or ad.get("href") or ""
            if url and not url.startswith("http"):
                url = "https://www.olx.ua" + url
            if not url:
                continue

            results.append({
                "source": "OLX",
                "title": str(title)[:80],
                "price": price,
                "url": url,
            })

    except Exception as e:
        logger.error(f"OLX parse error: {e}")

    return results


def _parse_price(text: str) -> int | None:
    text = text.replace("\xa0", " ").replace("грн", "").replace("₴", "").replace(" ", "")
    match = re.search(r"\b(\d{2,5})\b", text)
    if match:
        p = int(match.group(1))
        if 100 <= p <= 99999:
            return p
    return None
