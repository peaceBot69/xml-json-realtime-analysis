# parser/__init__.py
from .json_parser import parse_json, get_json_metadata
from .xml_parser  import parse_xml, get_xml_metadata

__all__ = ["parse_json", "get_json_metadata", "parse_xml", "get_xml_metadata"]
