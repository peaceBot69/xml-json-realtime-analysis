# tests/test_parsers.py — Unit tests for JSON and XML parsers

import pytest
from parser.json_parser import parse_json, get_json_metadata
from parser.xml_parser  import parse_xml,  get_xml_metadata


class TestJsonParser:

    def test_parse_returns_correct_count(self, sample_json_data):
        records, _ = parse_json(sample_json_data)
        assert len(records) == 3

    def test_parse_returns_float_elapsed(self, sample_json_data):
        _, elapsed = parse_json(sample_json_data)
        assert isinstance(elapsed, float)
        assert elapsed >= 0

    def test_record_fields_present(self, sample_json_data):
        records, _ = parse_json(sample_json_data)
        required = {"id", "mag", "place", "time", "status", "alert",
                    "tsunami", "lat", "lon", "depth"}
        for r in records:
            assert required.issubset(r.keys()), f"Missing fields in {r}"

    def test_magnitude_values_correct(self, sample_json_data):
        records, _ = parse_json(sample_json_data)
        mags = [r["mag"] for r in records]
        assert 2.5 in mags
        assert 6.4 in mags
        assert 7.2 in mags

    def test_coordinates_extracted(self, sample_json_data):
        records, _ = parse_json(sample_json_data)
        r = records[0]
        assert r["lon"] == pytest.approx(-66.6)
        assert r["lat"] == pytest.approx(18.2)
        assert r["depth"] == pytest.approx(10.0)

    def test_skips_null_magnitude(self):
        data = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature", "id": "no_mag",
                    "properties": {"mag": None, "place": "X", "time": 0,
                                   "status": "automatic", "tsunami": 0,
                                   "alert": None, "sig": 0, "magType": "md", "felt": None},
                    "geometry": {"type": "Point", "coordinates": [0, 0, 0]},
                }
            ],
        }
        records, _ = parse_json(data)
        assert len(records) == 0

    def test_empty_features_returns_empty(self):
        records, _ = parse_json({"type": "FeatureCollection", "features": []})
        assert records == []

    def test_invalid_structure_returns_empty(self):
        records, _ = parse_json({})
        assert records == []

    def test_tsunami_flag_parsed(self, sample_json_data):
        records, _ = parse_json(sample_json_data)
        tsunami_ids = [r["id"] for r in records if r["tsunami"] == 1]
        assert "eq002" in tsunami_ids
        assert "eq003" in tsunami_ids

    def test_metadata_extraction(self, sample_json_data):
        meta = get_json_metadata(sample_json_data)
        assert meta["count"] == 3
        assert meta["title"] == "Test Feed"


class TestXmlParser:

    def test_parse_returns_records(self, sample_xml_text):
        records, _ = parse_xml(sample_xml_text)
        assert len(records) == 2

    def test_parse_returns_elapsed(self, sample_xml_text):
        _, elapsed = parse_xml(sample_xml_text)
        assert isinstance(elapsed, float)
        assert elapsed >= 0

    def test_magnitude_parsed(self, sample_xml_text):
        records, _ = parse_xml(sample_xml_text)
        mags = [r["mag"] for r in records]
        assert 2.5 in mags
        assert 6.4 in mags

    def test_coordinates_parsed(self, sample_xml_text):
        records, _ = parse_xml(sample_xml_text)
        r = records[0]
        assert r["lat"] == pytest.approx(18.2)
        assert r["lon"] == pytest.approx(-66.6)

    def test_depth_converted_to_km(self, sample_xml_text):
        records, _ = parse_xml(sample_xml_text)
        # georss:elev = -10000 meters → depth = 10 km
        assert records[0]["depth"] == pytest.approx(10.0)

    def test_tsunami_flag(self, sample_xml_text):
        records, _ = parse_xml(sample_xml_text)
        assert records[1]["tsunami"] == 1

    def test_alert_parsed(self, sample_xml_text):
        records, _ = parse_xml(sample_xml_text)
        assert records[1]["alert"] == "yellow"

    def test_empty_string_returns_empty(self):
        records, _ = parse_xml("")
        assert records == []

    def test_malformed_xml_returns_empty(self):
        records, _ = parse_xml("<not valid xml>>>")
        assert records == []

    def test_metadata_extraction(self, sample_xml_text):
        meta = get_xml_metadata(sample_xml_text)
        assert meta["title"] == "Test Earthquake Feed"
