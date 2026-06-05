# tests/test_converter.py — Unit tests for format converter

import pytest
import json
from converter.converter import json_to_xml, xml_to_json, compare_sizes


class TestJsonToXml:

    def test_returns_string(self, sample_json_data):
        result = json_to_xml(sample_json_data)
        assert isinstance(result, str)

    def test_starts_with_xml_declaration(self, sample_json_data):
        result = json_to_xml(sample_json_data)
        assert result.startswith("<?xml")

    def test_contains_entry_elements(self, sample_json_data):
        result = json_to_xml(sample_json_data)
        assert result.count("<ns0:entry") > 0 or "entry" in result

    def test_contains_magnitudes(self, sample_json_data):
        result = json_to_xml(sample_json_data)
        assert "2.5" in result
        assert "6.4" in result
        assert "7.2" in result

    def test_empty_features(self):
        data = {"type": "FeatureCollection", "metadata": {}, "features": []}
        result = json_to_xml(data)
        assert isinstance(result, str)
        assert "<?xml" in result


class TestXmlToJson:

    def test_returns_dict(self, sample_xml_text):
        result = xml_to_json(sample_xml_text)
        assert isinstance(result, dict)

    def test_feature_collection_type(self, sample_xml_text):
        result = xml_to_json(sample_xml_text)
        assert result["type"] == "FeatureCollection"

    def test_correct_feature_count(self, sample_xml_text):
        result = xml_to_json(sample_xml_text)
        assert len(result["features"]) == 2

    def test_magnitude_values(self, sample_xml_text):
        result = xml_to_json(sample_xml_text)
        mags = [f["properties"]["mag"] for f in result["features"]]
        assert 2.5 in mags
        assert 6.4 in mags

    def test_coordinates_present(self, sample_xml_text):
        result = xml_to_json(sample_xml_text)
        coords = result["features"][0]["geometry"]["coordinates"]
        assert len(coords) == 3

    def test_metadata_count(self, sample_xml_text):
        result = xml_to_json(sample_xml_text)
        assert result["metadata"]["count"] == 2


class TestCompareSizes:

    def test_returns_dict(self, sample_json_data, sample_xml_text):
        result = compare_sizes(sample_json_data, sample_xml_text)
        assert isinstance(result, dict)

    def test_required_keys(self, sample_json_data, sample_xml_text):
        result = compare_sizes(sample_json_data, sample_xml_text)
        for key in ["json_kb", "xml_kb", "size_ratio", "verdict"]:
            assert key in result

    def test_sizes_positive(self, sample_json_data, sample_xml_text):
        result = compare_sizes(sample_json_data, sample_xml_text)
        assert result["json_kb"] > 0
        assert result["xml_kb"] > 0

    def test_size_ratio_positive(self, sample_json_data, sample_xml_text):
        result = compare_sizes(sample_json_data, sample_xml_text)
        assert result["size_ratio"] > 0

    def test_verdict_is_string(self, sample_json_data, sample_xml_text):
        result = compare_sizes(sample_json_data, sample_xml_text)
        assert isinstance(result["verdict"], str)
