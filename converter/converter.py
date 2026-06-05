# converter/converter.py — Convert between XML and JSON earthquake formats

import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from utils import get_logger

logger = get_logger("converter")


# ── JSON → XML ─────────────────────────────────────────────────────────────────

def json_to_xml(data: dict) -> str:
    """
    Convert USGS GeoJSON dict → ATOM XML string.
    Produces same structure as real USGS ATOM feed.
    """
    NS_ATOM   = "http://www.w3.org/2005/Atom"
    NS_GEORSS = "http://www.georss.org/georss"
    NS_EQ     = "http://earthquake.usgs.gov/rss"

    ET.register_namespace("",       NS_ATOM)
    ET.register_namespace("georss", NS_GEORSS)
    ET.register_namespace("eq",     NS_EQ)

    feed = ET.Element(f"{{{NS_ATOM}}}feed")

    meta = data.get("metadata", {})

    title_el = ET.SubElement(feed, f"{{{NS_ATOM}}}title")
    title_el.text = meta.get("title", "Earthquake Feed")

    updated_el = ET.SubElement(feed, f"{{{NS_ATOM}}}updated")
    updated_el.text = datetime.now(timezone.utc).isoformat()

    id_el = ET.SubElement(feed, f"{{{NS_ATOM}}}id")
    id_el.text = meta.get("url", "https://earthquake.usgs.gov")

    for feature in data.get("features", []):
        props  = feature.get("properties", {})
        coords = feature.get("geometry", {}).get("coordinates", [None, None, None])
        fid    = feature.get("id", "unknown")

        entry = ET.SubElement(feed, f"{{{NS_ATOM}}}entry")

        _sub(entry, f"{{{NS_ATOM}}}id",      fid)
        _sub(entry, f"{{{NS_ATOM}}}title",   props.get("title", ""))
        _sub(entry, f"{{{NS_ATOM}}}updated", _ms_to_iso(props.get("updated")))

        # GeoRSS point: "lat lon"
        lat, lon = coords[1], coords[0]
        if lat is not None and lon is not None:
            _sub(entry, f"{{{NS_GEORSS}}}point", f"{lat} {lon}")

        depth = coords[2]
        if depth is not None:
            _sub(entry, f"{{{NS_GEORSS}}}elev", str(-depth * 1000))  # km → m, negative

        _sub(entry, f"{{{NS_EQ}}}magnitude", str(props.get("mag", "")))
        _sub(entry, f"{{{NS_EQ}}}magtype",   props.get("magType", ""))
        _sub(entry, f"{{{NS_EQ}}}status",    props.get("status", ""))
        _sub(entry, f"{{{NS_EQ}}}tsunami",   str(props.get("tsunami", 0)))

        if props.get("alert"):
            _sub(entry, f"{{{NS_EQ}}}alert", props["alert"])

    xml_str = ET.tostring(feed, encoding="unicode", xml_declaration=False)
    logger.info(f"JSON→XML: converted {len(data.get('features', []))} features")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str


# ── XML → JSON ─────────────────────────────────────────────────────────────────

def xml_to_json(xml_text: str) -> dict:
    """
    Convert USGS ATOM XML string → GeoJSON-style dict.
    """
    NS = {
        "atom":   "http://www.w3.org/2005/Atom",
        "georss": "http://www.georss.org/georss",
        "eq":     "http://earthquake.usgs.gov/rss",
    }

    root    = ET.fromstring(xml_text)
    entries = root.findall("atom:entry", NS)
    features = []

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

        elev = txt("georss:elev")
        depth = abs(float(elev)) / 1000 if elev else None

        mag_text = txt("eq:magnitude")
        mag = float(mag_text) if mag_text else None

        fid = txt("atom:id") or "unknown"

        feature = {
            "type": "Feature",
            "id": fid,
            "properties": {
                "mag":     mag,
                "place":   txt("atom:title"),
                "time":    None,
                "updated": None,
                "status":  txt("eq:status"),
                "alert":   txt("eq:alert"),
                "tsunami": int(txt("eq:tsunami") or 0),
                "magType": txt("eq:magtype"),
                "felt":    None,
                "sig":     None,
                "title":   txt("atom:title"),
            },
            "geometry": {
                "type": "Point",
                "coordinates": [lon, lat, depth] if lon is not None else []
            }
        }
        features.append(feature)

    result = {
        "type": "FeatureCollection",
        "metadata": {
            "title":     _txt_root(root, "atom:title", NS),
            "generated": None,
            "count":     len(features),
        },
        "features": features
    }

    logger.info(f"XML→JSON: converted {len(features)} entries")
    return result


# ── Size Comparison ────────────────────────────────────────────────────────────

def compare_sizes(json_data: dict, xml_text: str) -> dict:
    """
    Compare serialized byte sizes of JSON vs XML representations.
    """
    json_str       = json.dumps(json_data, separators=(",", ":"))        # compact
    json_pretty    = json.dumps(json_data, indent=2)
    xml_converted  = json_to_xml(json_data)

    json_bytes        = len(json_str.encode("utf-8"))
    json_pretty_bytes = len(json_pretty.encode("utf-8"))
    xml_bytes         = len(xml_text.encode("utf-8"))
    xml_conv_bytes    = len(xml_converted.encode("utf-8"))

    result = {
        "json_compact_bytes":  json_bytes,
        "json_pretty_bytes":   json_pretty_bytes,
        "xml_original_bytes":  xml_bytes,
        "xml_converted_bytes": xml_conv_bytes,
        "json_kb":             round(json_bytes / 1024, 2),
        "xml_kb":              round(xml_bytes  / 1024, 2),
        "size_ratio":          round(xml_bytes / json_bytes, 2),
        "verdict":             "XML larger" if xml_bytes > json_bytes else "JSON larger",
    }

    logger.info(
        f"Size — JSON compact: {result['json_kb']}KB | "
        f"XML: {result['xml_kb']}KB | "
        f"ratio: {result['size_ratio']}x"
    )
    return result


# ── Helpers ────────────────────────────────────────────────────────────────────

def _sub(parent, tag, text):
    el = ET.SubElement(parent, tag)
    el.text = text if text is not None else ""
    return el


def _ms_to_iso(ms):
    if not ms:
        return ""
    try:
        return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()
    except Exception:
        return ""


def _txt_root(root, tag, ns):
    el = root.find(tag, ns)
    return el.text.strip() if el is not None and el.text else ""
