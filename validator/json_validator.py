# validator/json_validator.py — Validate JSON data against schema

import json
import jsonschema
from jsonschema import validate, ValidationError, SchemaError
from utils import get_logger
from config import JSON_SCHEMA

logger = get_logger("json_validator")


def load_schema(path: str = JSON_SCHEMA) -> dict | None:
    """Load JSON schema from file."""
    try:
        with open(path, "r") as f:
            schema = json.load(f)
        logger.info(f"JSON schema loaded from {path}")
        return schema
    except FileNotFoundError:
        logger.error(f"Schema file not found: {path}")
        return None
    except json.JSONDecodeError as e:
        logger.error(f"Schema file corrupt: {e}")
        return None


def validate_json(data: dict, schema: dict = None) -> tuple[bool, list[str]]:
    """
    Validate JSON data against earthquake schema.
    Returns (is_valid, list_of_errors)
    """
    if schema is None:
        schema = load_schema()
    if schema is None:
        return False, ["Schema could not be loaded"]

    errors = []
    try:
        validate(instance=data, schema=schema)
        logger.info("JSON validation PASSED")
        return True, []
    except ValidationError as e:
        errors.append(f"Validation error at {list(e.path)}: {e.message}")
        logger.warning(f"JSON validation FAILED: {e.message}")
        return False, errors
    except SchemaError as e:
        errors.append(f"Schema error: {e.message}")
        logger.error(f"Schema itself is invalid: {e.message}")
        return False, errors


def validate_json_all_errors(data: dict, schema: dict = None) -> tuple[bool, list[str]]:
    """
    Validate and collect ALL errors (not just first).
    Returns (is_valid, list_of_all_errors)
    """
    if schema is None:
        schema = load_schema()
    if schema is None:
        return False, ["Schema could not be loaded"]

    validator = jsonschema.Draft7Validator(schema)
    errors = [
        f"At {list(e.path)}: {e.message}"
        for e in validator.iter_errors(data)
    ]

    if errors:
        logger.warning(f"JSON validation found {len(errors)} error(s)")
        return False, errors

    logger.info("JSON validation PASSED — no errors")
    return True, []


def validate_feature(feature: dict, schema: dict = None) -> tuple[bool, list[str]]:
    """Validate a single GeoJSON feature."""
    if schema is None:
        schema = load_schema()
    if schema is None:
        return False, ["Schema could not be loaded"]

    feature_schema = schema.get("properties", {}).get("features", {}).get("items", {})
    if not feature_schema:
        return False, ["Could not extract feature schema"]

    try:
        validate(instance=feature, schema=feature_schema)
        return True, []
    except ValidationError as e:
        return False, [f"At {list(e.path)}: {e.message}"]
