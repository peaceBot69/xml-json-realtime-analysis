# fetcher/json_fetcher.py — Fetch live JSON data from USGS API

import time
import requests
from utils import get_logger
from config import MAX_RETRIES, RETRY_BACKOFF, REQUEST_TIMEOUT, SAMPLE_JSON

logger = get_logger("json_fetcher")


def fetch_json_once(url: str) -> dict | None:
    """
    Fetch JSON from URL with retry logic.
    Returns parsed dict on success, None on failure.
    """
    attempt = 0
    wait = RETRY_BACKOFF

    while attempt < MAX_RETRIES:
        attempt += 1
        try:
            logger.info(f"JSON fetch attempt {attempt}/{MAX_RETRIES} → {url}")
            response = requests.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()         # Raises error on 4xx/5xx
            data = response.json()
            logger.info(f"JSON fetch OK — {len(data.get('features', []))} features")
            return data

        except requests.exceptions.ConnectionError:
            logger.warning(f"Connection error on attempt {attempt}")
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout on attempt {attempt} (>{REQUEST_TIMEOUT}s)")
        except requests.exceptions.HTTPError as e:
            logger.warning(f"HTTP error on attempt {attempt}: {e}")
        except ValueError as e:
            logger.error(f"JSON decode failed: {e}")
            return None     # Bad JSON — no point retrying

        if attempt < MAX_RETRIES:
            logger.info(f"Retrying in {wait}s...")
            time.sleep(wait)
            wait *= 2       # Exponential backoff: 2s → 4s → 8s

    # All retries failed — fall back to sample data
    logger.error(f"All {MAX_RETRIES} attempts failed. Loading sample data.")
    return _load_sample_json()


def fetch_json_stream(url: str, interval: int):
    """
    Generator — yields fresh JSON data every `interval` seconds.
    Use in a loop: for data in fetch_json_stream(url, 30): ...
    """
    logger.info(f"Starting JSON stream — polling every {interval}s")
    while True:
        data = fetch_json_once(url)
        if data:
            yield data
        else:
            logger.warning("No data returned — skipping this poll")
        logger.info(f"Next JSON fetch in {interval}s")
        time.sleep(interval)


def _load_sample_json() -> dict | None:
    """Fallback — load local sample.json if API unreachable."""
    import json
    try:
        with open(SAMPLE_JSON, "r") as f:
            data = json.load(f)
        logger.info("Loaded fallback sample.json")
        return data
    except FileNotFoundError:
        logger.error(f"Sample file not found: {SAMPLE_JSON}")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Sample JSON corrupt: {e}")
        return None
