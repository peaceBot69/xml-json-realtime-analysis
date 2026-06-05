# converter/__init__.py — XML↔JSON conversion + size comparison

import json
import xml.etree.ElementTree as ET
from utils import get_logger

logger = get_logger("converter")


# ─────────────────────────────────────────────
# XML → JSON
# ─────────────────────────────────────────────

def xml_to_json(xml_text: str) -> dict:
    """
    Convert USGS ATOM XML to JSON-like dict.
    Returns dict of entries.
    """
    NS = {
        "atom":   "http://www.w3.org/2005/Atom",
        "georss": "http://www.georss.org/georss",
        "eq":     "http://earthquake.usgs.gov/rss",
    }

    try:
        root    = ET.fromstring(xml_text)
        entries = root.findall("atom:entry", NS)
        records = []

        for entry in entries:
            def txt(tag):
                el = entry.find(tag, NS)
                return el.text.strip() if el is not None and el.text else None

            point = txt("georss:point")
            lat, lon = None, None
            if point:
                parts = point.split()
                if len(parts) == 2:
                    lat, lon = float(parts[0]), float(parts[1])

            mag_text = txt("eq:magnitude")
            records.append({
                "id":      txt("atom:id"),
                "title":   txt("atom:title"),
                "updated": txt("atom:updated"),
                "mag":     float(mag_text) if mag_text else None,
                "depth":   abs(float(txt("georss:elev") or 0)) / 1000,
                "lat":     lat,
                "lon":     lon,
                "magType": txt("eq:magtype"),
                "status":  txt("eq:status"),
                "tsunami": int(txt("eq:tsunami") or 0),
                "alert":   txt("eq:alert"),
            })

        result = {"source": "converted_from_xml", "count": len(records), "records": records}
        logger.info(f"XML → JSON done — {len(records)} records converted")
        return result

    except ET.ParseError as e:
        logger.error(f"XML → JSON failed: {e}")
        return {}


# ─────────────────────────────────────────────
# JSON → XML
# ─────────────────────────────────────────────

def json_to_xml(json_data: dict) -> str:
    """
    Convert USGS GeoJSON dict to XML string.
    Returns XML string.
    """
    try:
        features = json_data.get("features", [])

        root = ET.Element("feed")
        root.set("xmlns", "http://www.w3.org/2005/Atom")
        root.set("source", "converted_from_json")

        title_el = ET.SubElement(root, "title")
        title_el.text = json_data.get("metadata", {}).get("title", "Earthquake Feed")

        count_el = ET.SubElement(root, "count")
        count_el.text = str(len(features))

        for f in features:
            props  = f.get("properties", {})
            coords = f.get("geometry", {}).get("coordinates", [None, None, None])

            entry = ET.SubElement(root, "entry")

            def add(tag, val):
                el = ET.SubElement(entry, tag)
                el.text = str(val) if val is not None else ""

            add("id",      f.get("id", ""))
            add("title",   props.get("title", ""))
            add("mag",     props.get("mag", ""))
            add("place",   props.get("place", ""))
            add("time",    props.get("time", ""))
            add("status",  props.get("status", ""))
            add("alert",   props.get("alert", ""))
            add("tsunami", props.get("tsunami", 0))
            add("magType", props.get("magType", ""))
            add("lon",     coords[0] if coords[0] is not None else "")
            add("lat",     coords[1] if coords[1] is not None else "")
            add("depth",   coords[2] if coords[2] is not None else "")

        # Pretty print
        _indent(root)
        xml_str = ET.tostring(root, encoding="unicode", xml_declaration=False)
        xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str

        logger.info(f"JSON → XML done — {len(features)} features converted")
        return xml_str

    except Exception as e:
        logger.error(f"JSON → XML failed: {e}")
        return ""


# ─────────────────────────────────────────────
# SIZE COMPARISON
# ─────────────────────────────────────────────

def compare_sizes(json_data: dict, xml_text: str) -> dict:
    """
    Compare byte sizes of JSON vs XML representation.
    Returns size comparison dict.
    """
    json_bytes = len(json.dumps(json_data).encode("utf-8"))
    xml_bytes  = len(xml_text.encode("utf-8"))

    smaller    = "JSON" if json_bytes < xml_bytes else "XML"
    diff_bytes = abs(json_bytes - xml_bytes)
    pct        = round((diff_bytes / max(json_bytes, xml_bytes)) * 100, 1)

    result = {
        "json_bytes": json_bytes,
        "xml_bytes":  xml_bytes,
        "json_kb":    round(json_bytes / 1024, 2),
        "xml_kb":     round(xml_bytes  / 1024, 2),
        "smaller":    smaller,
        "diff_bytes": diff_bytes,
        "diff_pct":   pct,
    }

    logger.info(f"Size compare — JSON:{result['json_kb']}KB "
                f"XML:{result['xml_kb']}KB — {smaller} smaller by {pct}%")
    return result


# ─────────────────────────────────────────────
# HELPER — indent XML for pretty print
# ─────────────────────────────────────────────

def _indent(elem, level=0):
    """Add indentation to XML tree for readable output."""
    indent = "\n" + "  " * level
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = indent + "  "
        if not elem.tail or not elem.tail.strip():
            elem.tail = indent
        for child in elem:
            _indent(child, level + 1)
        if not child.tail or not child.tail.strip():
            child.tail = indent
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = indent
