# fetcher/__init__.py
from .json_fetcher import fetch_json_once, fetch_json_stream
from .xml_fetcher import fetch_xml_once, fetch_xml_stream
from .async_fetcher import fetch_both, fetch_both_async

__all__ = [
    "fetch_json_once",
    "fetch_json_stream",
    "fetch_xml_once",
    "fetch_xml_stream",
    "fetch_both",
    "fetch_both_async",
]
