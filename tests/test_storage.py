# tests/test_storage.py — Unit tests for SQLite storage layer

import pytest
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Patch DB_PATH to a temp file before importing db
import config
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
config.DB_PATH = _tmp.name

from storage.db import (
    init_db, insert_records, query_all,
    query_by_magnitude, get_stats, clear_db, log_fetch
)


@pytest.fixture(autouse=True)
def fresh_db():
    """Reset DB before each test."""
    init_db()
    clear_db()
    yield
    clear_db()


class TestInitDb:

    def test_init_runs_without_error(self):
        init_db()  # idempotent — should not raise


class TestInsertRecords:

    def test_insert_returns_count(self, sample_records):
        n = insert_records(sample_records, "json")
        assert n == len(sample_records)

    def test_duplicate_insert_skipped(self, sample_records):
        insert_records(sample_records, "json")
        n2 = insert_records(sample_records, "json")
        assert n2 == 0  # all duplicates

    def test_empty_insert_returns_zero(self):
        assert insert_records([], "json") == 0

    def test_source_tag_stored(self, sample_records):
        insert_records(sample_records[:1], "xml")
        rows = query_all()
        assert rows[0]["source"] == "xml"


class TestQueryAll:

    def test_returns_list(self, sample_records):
        insert_records(sample_records, "json")
        rows = query_all()
        assert isinstance(rows, list)

    def test_returns_correct_count(self, sample_records):
        insert_records(sample_records, "json")
        rows = query_all()
        assert len(rows) == len(sample_records)

    def test_empty_db_returns_empty(self):
        assert query_all() == []

    def test_limit_respected(self, sample_records):
        insert_records(sample_records, "json")
        rows = query_all(limit=2)
        assert len(rows) == 2


class TestQueryByMagnitude:

    def test_filters_correctly(self, sample_records):
        insert_records(sample_records, "json")
        rows = query_by_magnitude(5.0)
        assert all(r["mag"] >= 5.0 for r in rows)

    def test_no_results_when_threshold_high(self, sample_records):
        insert_records(sample_records, "json")
        rows = query_by_magnitude(9.0)
        assert rows == []


class TestGetStats:

    def test_returns_dict(self, sample_records):
        insert_records(sample_records, "json")
        stats = get_stats()
        assert isinstance(stats, dict)

    def test_total_count(self, sample_records):
        insert_records(sample_records, "json")
        stats = get_stats()
        assert stats["total"] == len(sample_records)

    def test_tsunami_count(self, sample_records):
        insert_records(sample_records, "json")
        stats = get_stats()
        assert stats["tsunamis"] == 2

    def test_max_mag(self, sample_records):
        insert_records(sample_records, "json")
        stats = get_stats()
        assert stats["max_mag"] == pytest.approx(7.2)

    def test_empty_db_stats(self):
        stats = get_stats()
        assert stats["total"] == 0


class TestLogFetch:

    def test_log_runs_without_error(self):
        log_fetch("json", 10, 12.5, True)
        log_fetch("xml",   5,  45.0, False)
