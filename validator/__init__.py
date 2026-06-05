# validator/__init__.py — JSON + XML schema validation

import json
import xml.etree.ElementTree as ET
from utils import get_logger
from config import JSON_SCHEMA, XML_SCHEMA

logger = get_logger("validator")


# ─────────────────────────────────────────────
# JSON VALIDATION
# ─────────────────────────────────────────────

def validate_json(data: dict) -> tuple[list, list]:
    """
    Validate JSON data against earthquake_schema.json.
    Returns (is_valid, list_of_errors)
    """
    try:
        import jsonschema
    except ImportError:
        logger.warning("jsonschema not installed — skipping JSON validation")
        logger.warning("Run: pip install jsonschema")
        return True, []

    errors = []

    try:
        with open(JSON_SCHEMA, "r") as f:
            schema = json.load(f)

        validator = jsonschema.Draft7Validator(schema)
        raw_errors = list(validator.iter_errors(data))

        if not raw_errors:
            logger.info("JSON validation PASSED")
            return True, []

        for err in raw_errors:
            path = " -> ".join(str(p) for p in err.absolute_path)
            msg  = f"[{path}] {err.message}" if path else err.message
            errors.append(msg)
            logger.warning(f"JSON validation error: {msg}")

        logger.error(f"JSON validation FAILED — {len(errors)} error(s)")
        return False, errors

    except FileNotFoundError:
        msg = f"Schema file not found: {JSON_SCHEMA}"
        logger.error(msg)
        return False, [msg]


# ─────────────────────────────────────────────
# XML VALIDATION
# ─────────────────────────────────────────────

def validate_xml(xml_text: str) -> tuple[list, list]:
    """
    Validate XML against earthquake_schema.xsd using lxml.
    Returns (is_valid, list_of_errors)
    """
    try:
        from lxml import etree
    except ImportError:
        logger.warning("lxml not installed — skipping XML validation")
        return True, []

    errors = []

    try:
        with open(XML_SCHEMA, "rb") as f:
            schema_doc = etree.parse(f)
        xmlschema = etree.XMLSchema(schema_doc)
        xml_doc   = etree.fromstring(xml_text.encode("utf-8"))
        is_valid  = xmlschema.validate(xml_doc)

        if is_valid:
            logger.info("XML validation PASSED")
            return True, []

        for err in xmlschema.error_log:
            msg = f"Line {err.line}: {err.message}"
            errors.append(msg)
            logger.warning(f"XML validation error: {msg}")

        logger.error(f"XML validation FAILED — {len(errors)} error(s)")
        return False, errors

    except FileNotFoundError:
        msg = f"XSD schema not found: {XML_SCHEMA}"
        logger.error(msg)
        return False, [msg]
    except Exception as e:
        return False, [str(e)]


# ─────────────────────────────────────────────
# QUICK CHECKS (no extra library needed)
# ─────────────────────────────────────────────

def quick_check_json(data: dict) -> tuple[list, list]:
    """Fast manual JSON structure check — no jsonschema needed."""
    errors = []

    if not isinstance(data, dict):
        return False, ["Root must be a JSON object"]
    if "features" not in data:
        errors.append("Missing key: 'features'")
    if "metadata" not in data:
        errors.append("Missing key: 'metadata'")
    if data.get("type") != "FeatureCollection":
        errors.append("'type' must be 'FeatureCollection'")

    for i, f in enumerate(data.get("features", [])):
        if f.get("properties", {}).get("mag") is None:
            errors.append(f"Feature {i}: missing magnitude")
        if not f.get("geometry", {}).get("coordinates"):
            errors.append(f"Feature {i}: missing coordinates")

    if errors:
        for e in errors: logger.warning(f"  {e}")
        return False, errors

    logger.info("Quick JSON check PASSED")
    return True, []


def quick_check_xml(xml_text: str) -> tuple[list, list]:
    """Fast manual XML structure check — no lxml needed."""
    errors = []
    NS = {
        "atom": "http://www.w3.org/2005/Atom",
        "eq":   "http://earthquake.usgs.gov/rss",
    }

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        return False, [f"XML not well-formed: {e}"]

    entries = root.findall("atom:entry", NS)
    if not entries:
        errors.append("No <entry> elements found")

    for i, entry in enumerate(entries):
        if entry.find("eq:magnitude", NS) is None:
            errors.append(f"Entry {i}: missing <eq:magnitude>")
        if entry.find("atom:title", NS) is None:
            errors.append(f"Entry {i}: missing <atom:title>")

    if errors:
        for e in errors: logger.warning(f"  {e}")
        return False, errors

    logger.info("Quick XML check PASSED")
    return True, []
