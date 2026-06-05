# tests/test_anomaly.py — Unit tests for anomaly detection

import pytest
from analyzer.anomaly import (
    detect_by_threshold, detect_by_zscore, detect_tsunami,
    detect_depth_anomalies, score_severity, rank_by_severity, detect_anomalies
)


class TestDetectByThreshold:

    def test_flags_above_threshold(self, sample_records):
        flagged = detect_by_threshold(sample_records, threshold=5.0)
        mags = [r["mag"] for r in flagged]
        assert all(m >= 5.0 for m in mags)

    def test_count_correct(self, sample_records):
        # eq002=6.4, eq003=7.2 are above 5.0
        flagged = detect_by_threshold(sample_records, threshold=5.0)
        assert len(flagged) == 2

    def test_anomaly_type_set(self, sample_records):
        flagged = detect_by_threshold(sample_records, threshold=5.0)
        for r in flagged:
            assert r["anomaly_type"] == "threshold"

    def test_none_flagged_when_threshold_high(self, sample_records):
        flagged = detect_by_threshold(sample_records, threshold=9.0)
        assert len(flagged) == 0

    def test_all_flagged_when_threshold_zero(self, sample_records):
        flagged = detect_by_threshold(sample_records, threshold=0.0)
        assert len(flagged) == len(sample_records)


class TestDetectByZscore:

    def test_returns_list(self, sample_records):
        result = detect_by_zscore(sample_records)
        assert isinstance(result, list)

    def test_zscore_field_present(self, sample_records):
        result = detect_by_zscore(sample_records, z_threshold=1.0)
        for r in result:
            assert "z_score" in r

    def test_anomaly_type_zscore(self, sample_records):
        result = detect_by_zscore(sample_records, z_threshold=1.0)
        for r in result:
            assert r["anomaly_type"] == "zscore"

    def test_single_record_returns_empty(self):
        result = detect_by_zscore([{"mag": 3.0, "id": "x"}])
        assert result == []

    def test_identical_mags_returns_empty(self):
        records = [{"mag": 3.0, "id": f"x{i}"} for i in range(5)]
        result = detect_by_zscore(records)
        assert result == []


class TestDetectTsunami:

    def test_flags_tsunami_records(self, sample_records):
        flagged = detect_tsunami(sample_records)
        assert len(flagged) == 2

    def test_tsunami_type_set(self, sample_records):
        flagged = detect_tsunami(sample_records)
        for r in flagged:
            assert r["anomaly_type"] == "tsunami"

    def test_no_tsunamis(self):
        records = [{"id": "x", "tsunami": 0, "mag": 3.0}]
        assert detect_tsunami(records) == []


class TestDetectDepthAnomalies:

    def test_shallow_flagged(self):
        records = [{"id": "x", "mag": 3.0, "depth": 5.0}]
        flagged = detect_depth_anomalies(records)
        assert len(flagged) == 1
        assert flagged[0]["anomaly_type"] == "shallow_depth"

    def test_deep_flagged(self):
        records = [{"id": "x", "mag": 3.0, "depth": 500.0}]
        flagged = detect_depth_anomalies(records)
        assert len(flagged) == 1
        assert flagged[0]["anomaly_type"] == "deep_focus"

    def test_normal_depth_not_flagged(self):
        records = [{"id": "x", "mag": 3.0, "depth": 50.0}]
        assert detect_depth_anomalies(records) == []

    def test_none_depth_skipped(self):
        records = [{"id": "x", "mag": 3.0, "depth": None}]
        assert detect_depth_anomalies(records) == []

    def test_sample_shallow_count(self, sample_records):
        # depth 3.0 and 2.0 are shallow (<10km)
        flagged = detect_depth_anomalies(sample_records)
        shallow = [r for r in flagged if r["anomaly_type"] == "shallow_depth"]
        assert len(shallow) == 2


class TestScoreSeverity:

    def test_score_in_range(self, sample_records):
        for r in sample_records:
            score = score_severity(r)
            assert 0.0 <= score <= 10.0

    def test_tsunami_increases_score(self):
        base = {"mag": 3.0, "tsunami": 0, "alert": None, "depth": 50.0}
        tsun = {"mag": 3.0, "tsunami": 1, "alert": None, "depth": 50.0}
        assert score_severity(tsun) > score_severity(base)

    def test_alert_red_highest(self):
        red    = {"mag": 3.0, "tsunami": 0, "alert": "red",   "depth": 50.0}
        orange = {"mag": 3.0, "tsunami": 0, "alert": "orange","depth": 50.0}
        assert score_severity(red) > score_severity(orange)

    def test_higher_mag_higher_score(self):
        lo = {"mag": 2.0, "tsunami": 0, "alert": None, "depth": 50.0}
        hi = {"mag": 7.0, "tsunami": 0, "alert": None, "depth": 50.0}
        assert score_severity(hi) > score_severity(lo)


class TestRankBySeverity:

    def test_sorted_descending(self, sample_records):
        ranked = rank_by_severity(sample_records)
        scores = [r["severity_score"] for r in ranked]
        assert scores == sorted(scores, reverse=True)

    def test_severity_score_field_added(self, sample_records):
        ranked = rank_by_severity(sample_records)
        for r in ranked:
            assert "severity_score" in r

    def test_length_preserved(self, sample_records):
        ranked = rank_by_severity(sample_records)
        assert len(ranked) == len(sample_records)


class TestDetectAnomalies:

    def test_returns_all_keys(self, sample_records):
        result = detect_anomalies(sample_records)
        assert "threshold_anomalies" in result
        assert "zscore_anomalies"    in result
        assert "tsunami_events"      in result
        assert "depth_anomalies"     in result
        assert "summary"             in result

    def test_summary_total_count(self, sample_records):
        result = detect_anomalies(sample_records)
        assert result["summary"]["total_records"] == len(sample_records)

    def test_empty_returns_empty(self):
        assert detect_anomalies([]) == {}
