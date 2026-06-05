# fetcher/xml_fetcher.py — Fetch live XML data from USGS ATOM feed

import time
import requests
from utils import get_logger
from config import MAX_RETRIES, RETRY_BACKOFF, REQUEST_TIMEOUT, SAMPLE_XML

logger = get_logger("xml_fetcher")


def fetch_xml_once(url: str) -> str | None:
    """
    Fetch raw XML string from URL with retry logic.
    Returns XML string on success, None on failure.
    """
    attempt = 0
    wait = RETRY_BACKOFF

    while attempt < MAX_RETRIES:
        attempt += 1
        try:
            logger.info(f"XML fetch attempt {attempt}/{MAX_RETRIES} → {url}")
            response = requests.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()

            # Verify response is actually XML
            content_type = response.headers.get("Content-Type", "")
            if "xml" not in content_type and not response.text.strip().startswith("<"):
                logger.warning(f"Unexpected content-type: {content_type}")

            size_kb = len(response.content) / 1024
            logger.info(f"XML fetch OK — {size_kb:.2f} KB received")
            return response.text

        except requests.exceptions.ConnectionError:
            logger.warning(f"Connection error on attempt {attempt}")
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout on attempt {attempt} (>{REQUEST_TIMEOUT}s)")
        except requests.exceptions.HTTPError as e:
            logger.warning(f"HTTP error on attempt {attempt}: {e}")

        if attempt < MAX_RETRIES:
            logger.info(f"Retrying in {wait}s...")
            time.sleep(wait)
            wait *= 2       # Exponential backoff: 2s → 4s → 8s

    # All retries failed — fall back to sample data
    logger.error(f"All {MAX_RETRIES} attempts failed. Loading sample data.")
    return _load_sample_xml()


def fetch_xml_stream(url: str, interval: int):
    """
    Generator — yields fresh XML string every `interval` seconds.
    Use in a loop: for xml_text in fetch_xml_stream(url, 30): ...
    """
    logger.info(f"Starting XML stream — polling every {interval}s")
    while True:
        xml_text = fetch_xml_once(url)
        if xml_text:
            yield xml_text
        else:
            logger.warning("No XML data returned — skipping this poll")
        logger.info(f"Next XML fetch in {interval}s")
        time.sleep(interval)


def _load_sample_xml() -> str | None:
    """Fallback — load local sample.xml if API unreachable."""
    try:
        with open(SAMPLE_XML, "r", encoding="utf-8") as f:
            text = f.read()
        logger.info("Loaded fallback sample.xml")
        return text
    except FileNotFoundError:
        logger.error(f"Sample file not found: {SAMPLE_XML}")
        return None
    except Exception as e:
        logger.error(f"Sample XML read error: {e}")
        return None
