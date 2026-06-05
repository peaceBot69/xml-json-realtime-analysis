# fetcher/async_fetcher.py — Fetch XML and JSON simultaneously using asyncio + aiohttp

import asyncio
import aiohttp
import json
import time
from utils import get_logger
from config import JSON_URL, XML_URL, MAX_RETRIES, RETRY_BACKOFF, REQUEST_TIMEOUT, SAMPLE_JSON, SAMPLE_XML

logger = get_logger("async_fetcher")


async def fetch_json_async(session: aiohttp.ClientSession, url: str) -> dict | None:
    """Async JSON fetch with retry logic."""
    wait = RETRY_BACKOFF
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"[JSON] Attempt {attempt}/{MAX_RETRIES}")
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
                logger.info(f"[JSON] OK — {len(data.get('features', []))} features")
                return data
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.warning(f"[JSON] Attempt {attempt} failed: {e}")
            if attempt < MAX_RETRIES:
                await asyncio.sleep(wait)
                wait *= 2

    logger.error("[JSON] All attempts failed — loading sample")
    return _load_sample_json()


async def fetch_xml_async(session: aiohttp.ClientSession, url: str) -> str | None:
    """Async XML fetch with retry logic."""
    wait = RETRY_BACKOFF
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"[XML] Attempt {attempt}/{MAX_RETRIES}")
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)) as resp:
                resp.raise_for_status()
                text = await resp.text()
                logger.info(f"[XML] OK — {len(text)/1024:.2f} KB")
                return text
        except (aiohttp.ClientError, asyncio.TimeoutError) as e:
            logger.warning(f"[XML] Attempt {attempt} failed: {e}")
            if attempt < MAX_RETRIES:
                await asyncio.sleep(wait)
                wait *= 2

    logger.error("[XML] All attempts failed — loading sample")
    return _load_sample_xml()


async def fetch_both_async(json_url: str = JSON_URL, xml_url: str = XML_URL) -> dict:
    """
    Fetch JSON and XML simultaneously.
    Returns {
        'json_data': dict,
        'xml_text': str,
        'json_time': float,
        'xml_time': float,
        'total_time': float
    }
    """
    start_total = time.perf_counter()

    async with aiohttp.ClientSession() as session:
        t0 = time.perf_counter()

        json_task = asyncio.create_task(fetch_json_async(session, json_url))
        xml_task  = asyncio.create_task(fetch_xml_async(session, xml_url))

        json_data, xml_text = await asyncio.gather(json_task, xml_task)

    total_time = time.perf_counter() - start_total

    logger.info(f"Both fetched in {total_time:.3f}s (parallel)")

    return {
        "json_data":  json_data,
        "xml_text":   xml_text,
        "total_time": total_time,
    }


def fetch_both(json_url: str = JSON_URL, xml_url: str = XML_URL) -> dict:
    """
    Synchronous wrapper around fetch_both_async.
    Use this from non-async code.
    """
    return asyncio.run(fetch_both_async(json_url, xml_url))


async def stream_both_async(json_url: str = JSON_URL, xml_url: str = XML_URL, interval: int = 30):
    """
    Async generator — yields fresh {json_data, xml_text} every `interval` seconds.
    Both fetched in parallel each cycle.
    """
    logger.info(f"Starting parallel stream — interval={interval}s")
    while True:
        result = await fetch_both_async(json_url, xml_url)
        yield result
        logger.info(f"Next parallel fetch in {interval}s")
        await asyncio.sleep(interval)


# ── Fallbacks ──────────────────────────────────────────────────────────────────

def _load_sample_json() -> dict | None:
    try:
        with open(SAMPLE_JSON) as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Sample JSON load failed: {e}")
        return None


def _load_sample_xml() -> str | None:
    try:
        with open(SAMPLE_XML, encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        logger.error(f"Sample XML load failed: {e}")
        return None
