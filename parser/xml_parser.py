# parser/xml_parser.py — Parse raw XML string into clean records

import time
import xml.etree.ElementTree as ET
from utils import get_logger

logger = get_logger("xml_parser")

# XML namespaces used in USGS ATOM feed
NS = {
    "atom":   "http://www.w3.org/2005/Atom",
    "georss": "http://www.georss.org/georss",
    "eq":     "http://earthquake.usgs.gov/rss",
}


def parse_xml(xml_text: str) -> tuple[list[dict], float]:
    """
    Parse USGS ATOM XML string into list of clean earthquake records.
    Returns (records, parse_time_seconds)
    """
    start = time.perf_counter()

    if not xml_text or not xml_text.strip():
        logger.error("Empty XML string received")
        return [], 0.0

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        logger.error(f"XML parse error — malformed XML: {e}")
        return [], 0.0

    entries = root.findall("atom:entry", NS)

    if not entries:
        logger.warning("No <entry> elements found in XML")
        return [], 0.0

    records = []

    for entry in entries:
        try:
            # Get text safely
            def txt(tag):
                el = entry.find(tag, NS)
                return el.text.strip() if el is not None and el.text else None

            # Parse lat/lon from georss:point → "lat lon"
            point = txt("georss:point")
            lat, lon = None, None
            if point:
                parts = point.split()
                if len(parts) == 2:
                    lat = float(parts[0])
                    lon = float(parts[1])

            # Parse magnitude safely
            mag_text = txt("eq:magnitude") or txt("eq:mag")
            if not mag_text:
                title_text = txt("atom:title") or ""
                import re
                match = re.search(r'M\s*([\d.]+)', title_text)
                if match:
                    mag_text = match.group(1)
                        
            mag = float(mag_text) if mag_text else None

            if mag is None:
                logger.warning(f"Skipping entry — no magnitude")
                continue

            # Parse depth from georss:elev (in meters, negative = below surface)
            elev_text = txt("georss:elev")
            depth = abs(float(elev_text)) / 1000 if elev_text else None  # convert m→km

            record = {
                "id":      txt("atom:id"),
                "title":   txt("atom:title"),
                "updated": txt("atom:updated"),
                "mag":     mag,
                "depth":   depth,
                "lat":     lat,
                "lon":     lon,
                "magType": txt("eq:magtype"),
                "status":  txt("eq:status"),
                "tsunami": int(txt("eq:tsunami") or 0),
                "alert":   txt("eq:alert"),
            }

            records.append(record)

        except Exception as e:
            logger.warning(f"Skipping malformed entry: {e}")
            continue

    elapsed = time.perf_counter() - start

    logger.info(f"XML parsed {len(records)} records in {elapsed*1000:.3f}ms")
    return records, elapsed


def get_xml_metadata(xml_text: str) -> dict:
    """Extract feed-level metadata from XML."""
    try:
        root = ET.fromstring(xml_text)
        return {
            "title":   _txt(root, "atom:title"),
            "updated": _txt(root, "atom:updated"),
            "id":      _txt(root, "atom:id"),
        }
    except Exception:
        return {}


def _txt(root, tag):
    el = root.find(tag, NS)
    return el.text.strip() if el is not None and el.text else None
