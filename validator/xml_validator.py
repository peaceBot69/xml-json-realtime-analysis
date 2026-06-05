# validator/xml_validator.py — Validate XML data against XSD schema

from lxml import etree
from utils import get_logger
from config import XML_SCHEMA

logger = get_logger("xml_validator")


def load_xsd(path: str = XML_SCHEMA) -> etree.XMLSchema | None:
    """Load and compile XSD schema."""
    try:
        with open(path, "rb") as f:
            xsd_doc = etree.parse(f)
        schema = etree.XMLSchema(xsd_doc)
        logger.info(f"XSD schema loaded from {path}")
        return schema
    except FileNotFoundError:
        logger.error(f"XSD file not found: {path}")
        return None
    except etree.XMLSchemaParseError as e:
        logger.error(f"XSD parse error: {e}")
        return None


def validate_xml(xml_text: str, schema: etree.XMLSchema = None) -> tuple[bool, list[str]]:
    """
    Validate XML string against earthquake XSD schema.
    Returns (is_valid, list_of_errors)
    """
    if schema is None:
        schema = load_xsd()
    if schema is None:
        return False, ["XSD schema could not be loaded"]

    try:
        doc = etree.fromstring(xml_text.encode("utf-8"))
    except etree.XMLSyntaxError as e:
        logger.error(f"XML syntax error: {e}")
        return False, [f"XML syntax error: {e}"]

    is_valid = schema.validate(doc)
    errors = [str(e) for e in schema.error_log]

    if is_valid:
        logger.info("XML validation PASSED")
    else:
        logger.warning(f"XML validation FAILED — {len(errors)} error(s)")

    return is_valid, errors


def validate_xml_wellformed(xml_text: str) -> tuple[bool, str]:
    """
    Check XML is well-formed (parseable) even without schema.
    Returns (is_wellformed, error_message)
    """
    try:
        etree.fromstring(xml_text.encode("utf-8"))
        logger.info("XML is well-formed")
        return True, ""
    except etree.XMLSyntaxError as e:
        logger.warning(f"XML not well-formed: {e}")
        return False, str(e)


def get_xml_errors(xml_text: str, schema: etree.XMLSchema = None) -> list[str]:
    """Return all validation errors as list of strings."""
    _, errors = validate_xml(xml_text, schema)
    return errors
