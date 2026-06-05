# tests/test_analyzer.py — Unit tests for analyzer module

import pytest
from analyzer.analyzer import (
    summarize, magnitude_distribution, compare_sources, top_n
)


class TestSummarize:

    def test_returns_dict(self, sample_records):
        result = summarize(sample_records)
        assert isinstance(result, dict)

    def test_count_correct(self, sample_records):
        result = summarize(sample_records)
        assert result["count"] == 5

    def test_mag_min_max(self, sample_records):
        result = summarize(sample_records)
        assert result["mag_min"] == pytest.approx(0.9)
        assert result["mag_max"] == pytest.approx(7.2)

    def test_mag_mean_reasonable(self, sample_records):
        result = summarize(sample_records)
        assert 0.9 <= result["mag_mean"] <= 7.2

    def test_tsunami_count(self, sample_records):
        result = summarize(sample_records)
        assert result["tsunami_count"] == 2

    def test_empty_returns_empty_dict(self):
        assert summarize([]) == {}

    def test_alert_counts_present(self, sample_records):
        result = summarize(sample_records)
        assert "alert_counts" in result
        assert isinstance(result["alert_counts"], dict)

    def test_depth_mean_present(self, sample_records):
        result = summarize(sample_records)
        assert result["depth_mean"] is not None


class TestMagnitudeDistribution:

    def test_returns_all_buckets(self, sample_records):
        dist = magnitude_distribution(sample_records)
        assert "micro (<2.0)" in dist
        assert "minor (2.0–3.9)" in dist
        assert "major (7.0+)" in dist

    def test_bucket_counts_sum_to_total(self, sample_records):
        dist = magnitude_distribution(sample_records)
        assert sum(dist.values()) == len(sample_records)

    def test_micro_bucket(self, sample_records):
        dist = magnitude_distribution(sample_records)
        # eq005 (0.9) is micro
        assert dist["micro (<2.0)"] == 2

    def test_major_bucket(self, sample_records):
        dist = magnitude_distribution(sample_records)
        # eq003 (7.2) is major
        assert dist["major (7.0+)"] == 1

    def test_strong_bucket(self, sample_records):
        dist = magnitude_distribution(sample_records)
        # eq002 (6.4) is strong
        assert dist["strong (6.0–6.9)"] == 1

    def test_empty_records(self):
        dist = magnitude_distribution([])
        assert all(v == 0 for v in dist.values())

    def test_skips_none_magnitude(self):
        records = [{"mag": None}, {"mag": 3.0}]
        dist = magnitude_distribution(records)
        assert sum(dist.values()) == 1


class TestCompareSources:

    def test_count_match_when_same(self, sample_records):
        result = compare_sources(sample_records, sample_records)
        assert result["count_match"] is True

    def test_count_mismatch(self, sample_records):
        result = compare_sources(sample_records, sample_records[:2])
        assert result["count_match"] is False

    def test_json_count(self, sample_records):
        result = compare_sources(sample_records, sample_records)
        assert result["json_count"] == 5

    def test_mean_mags_equal_same_data(self, sample_records):
        result = compare_sources(sample_records, sample_records)
        assert result["json_mag_mean"] == result["xml_mag_mean"]


class TestTopN:

    def test_returns_n_records(self, sample_records):
        result = top_n(sample_records, n=3)
        assert len(result) == 3

    def test_sorted_descending(self, sample_records):
        result = top_n(sample_records, n=5)
        mags = [r["mag"] for r in result]
        assert mags == sorted(mags, reverse=True)

    def test_top1_is_highest_mag(self, sample_records):
        result = top_n(sample_records, n=1)
        assert result[0]["mag"] == 7.2

    def test_n_larger_than_list(self, sample_records):
        result = top_n(sample_records, n=100)
        assert len(result) == len(sample_records)

    def test_empty_returns_empty(self):
        assert top_n([], n=5) == []
