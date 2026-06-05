# parser/json_parser.py — Parse raw JSON dict into clean records

import time
from utils import get_logger

logger = get_logger("json_parser")


def parse_json(data: dict) -> tuple[list[dict], float]:
    """
    Parse USGS GeoJSON dict into list of clean earthquake records.
    Returns (records, parse_time_seconds)
    """
    start = time.perf_counter()

    if not data or "features" not in data:
        logger.error("Invalid JSON structure — missing 'features' key")
        return [], 0.0

    records = []

    for feature in data["features"]:
        try:
            props = feature.get("properties", {})
            coords = feature.get("geometry", {}).get("coordinates", [None, None, None])

            record = {
                "id":        feature.get("id", "unknown"),
                "mag":       props.get("mag"),
                "place":     props.get("place", "Unknown"),
                "time":      props.get("time"),
                "status":    props.get("status", "unknown"),
                "alert":     props.get("alert"),
                "tsunami":   props.get("tsunami", 0),
                "felt":      props.get("felt"),
                "sig":       props.get("sig"),
                "magType":   props.get("magType"),
                "lon":       coords[0] if len(coords) > 0 else None,
                "lat":       coords[1] if len(coords) > 1 else None,
                "depth":     coords[2] if len(coords) > 2 else None,
            }

            # Skip records with no magnitude
            if record["mag"] is None:
                logger.warning(f"Skipping record {record['id']} — no magnitude")
                continue

            records.append(record)

        except Exception as e:
            logger.warning(f"Skipping malformed feature: {e}")
            continue

    elapsed = time.perf_counter() - start

    logger.info(f"JSON parsed {len(records)} records in {elapsed*1000:.3f}ms")
    return records, elapsed


def get_json_metadata(data: dict) -> dict:
    """Extract metadata from JSON response."""
    meta = data.get("metadata", {})
    return {
        "count":     meta.get("count", 0),
        "title":     meta.get("title", ""),
        "generated": meta.get("generated"),
        "api":       meta.get("api", ""),
        "url":       meta.get("url", ""),
    }
