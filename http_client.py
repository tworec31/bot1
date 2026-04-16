import aiohttp
import logging

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "uk-UA,uk;q=0.9,ru;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

TIMEOUT = aiohttp.ClientTimeout(total=8)


async def fetch_html(url: str, headers: dict = None, params: dict = None) -> str | None:
    try:
        h = {**HEADERS, **(headers or {})}
        async with aiohttp.ClientSession(headers=h, timeout=TIMEOUT) as session:
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    raw = await resp.read()
                    enc = resp.charset or 'windows-1251'
                    try:
                        return raw.decode(enc)
                    except (UnicodeDecodeError, LookupError):
                        return raw.decode('utf-8', errors='replace')
                logger.warning(f"HTTP {resp.status} для {url}")
                return None
    except Exception as e:
        logger.warning(f"fetch_html error ({url}): {e}")
        return None


async def fetch_json(url: str, headers: dict = None, params: dict = None) -> dict | list | None:
    try:
        h = {**HEADERS, "Accept": "application/json", **(headers or {})}
        async with aiohttp.ClientSession(headers=h, timeout=TIMEOUT) as session:
            async with session.get(url, params=params) as resp:
                if resp.status == 200:
                    return await resp.json(content_type=None)
                logger.warning(f"HTTP {resp.status} для {url}")
                return None
    except Exception as e:
        logger.warning(f"fetch_json error ({url}): {e}")
        return None
