# tests/conftest.py — Shared fixtures for all test modules

import pytest
import json
import os
import sys

# Make project root importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ── Minimal sample data fixtures ──────────────────────────────────────────────

@pytest.fixture
def sample_json_data():
    """Minimal valid GeoJSON with 3 earthquake features."""
    return {
        "type": "FeatureCollection",
        "metadata": {
            "generated": 1711000000000,
            "url": "https://earthquake.usgs.gov",
            "title": "Test Feed",
            "status": 200,
            "api": "1.10.3",
            "count": 3,
        },
        "features": [
            {
                "type": "Feature",
                "id": "eq001",
                "properties": {
                    "mag": 2.5, "place": "Test Place A", "time": 1711000100000,
                    "updated": 1711000200000, "status": "automatic",
                    "tsunami": 0, "alert": None, "sig": 96,
                    "magType": "md", "felt": None,
                },
                "geometry": {"type": "Point", "coordinates": [-66.6, 18.2, 10.0]},
            },
            {
                "type": "Feature",
                "id": "eq002",
                "properties": {
                    "mag": 6.4, "place": "Test Place B", "time": 1711000200000,
                    "updated": 1711000300000, "status": "reviewed",
                    "tsunami": 1, "alert": "yellow", "sig": 630,
                    "magType": "mww", "felt": 450,
                },
                "geometry": {"type": "Point", "coordinates": [-126.0, 40.5, 10.0]},
            },
            {
                "type": "Feature",
                "id": "eq003",
                "properties": {
                    "mag": 7.2, "place": "Test Place C", "time": 1711000300000,
                    "updated": 1711000400000, "status": "reviewed",
                    "tsunami": 1, "alert": "orange", "sig": 850,
                    "magType": "mww", "felt": 2100,
                },
                "geometry": {"type": "Point", "coordinates": [-175.3, -20.1, 35.0]},
            },
        ],
    }


@pytest.fixture
def sample_xml_text():
    """Minimal valid USGS ATOM XML with 2 entries."""
    return """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:georss="http://www.georss.org/georss"
      xmlns:eq="http://earthquake.usgs.gov/rss">
  <title>Test Earthquake Feed</title>
  <updated>2024-03-21T00:00:00Z</updated>
  <id>https://earthquake.usgs.gov/test</id>
  <entry>
    <id>eq001</id>
    <title>M 2.5 - Test Place A</title>
    <updated>2024-03-21T00:01:00Z</updated>
    <georss:point>18.2 -66.6</georss:point>
    <georss:elev>-10000</georss:elev>
    <eq:magnitude>2.5</eq:magnitude>
    <eq:magtype>md</eq:magtype>
    <eq:status>automatic</eq:status>
    <eq:tsunami>0</eq:tsunami>
  </entry>
  <entry>
    <id>eq002</id>
    <title>M 6.4 - Test Place B</title>
    <updated>2024-03-21T00:02:00Z</updated>
    <georss:point>40.5 -126.0</georss:point>
    <georss:elev>-10000</georss:elev>
    <eq:magnitude>6.4</eq:magnitude>
    <eq:magtype>mww</eq:magtype>
    <eq:status>reviewed</eq:status>
    <eq:tsunami>1</eq:tsunami>
    <eq:alert>yellow</eq:alert>
  </entry>
</feed>"""


@pytest.fixture
def sample_records():
    """Pre-parsed clean records list."""
    return [
        {"id": "eq001", "mag": 2.5,  "place": "Test Place A", "time": 1711000100000,
         "status": "automatic", "alert": None,     "tsunami": 0, "felt": None,
         "sig": 96,  "magType": "md",  "lon": -66.6,  "lat": 18.2,  "depth": 10.0},
        {"id": "eq002", "mag": 6.4,  "place": "Test Place B", "time": 1711000200000,
         "status": "reviewed",  "alert": "yellow", "tsunami": 1, "felt": 450,
         "sig": 630, "magType": "mww", "lon": -126.0, "lat": 40.5,  "depth": 10.0},
        {"id": "eq003", "mag": 7.2,  "place": "Test Place C", "time": 1711000300000,
         "status": "reviewed",  "alert": "orange", "tsunami": 1, "felt": 2100,
         "sig": 850, "magType": "mww", "lon": -175.3, "lat": -20.1, "depth": 35.0},
        {"id": "eq004", "mag": 1.2,  "place": "Test Place D", "time": 1711000400000,
         "status": "automatic", "alert": None,     "tsunami": 0, "felt": None,
         "sig": 22,  "magType": "md",  "lon": -122.7, "lat": 38.8,  "depth": 3.0},
        {"id": "eq005", "mag": 0.9,  "place": "Test Place E", "time": 1711000500000,
         "status": "automatic", "alert": None,     "tsunami": 0, "felt": None,
         "sig": 14,  "magType": "md",  "lon": -122.8, "lat": 38.8,  "depth": 2.0},
    ]
