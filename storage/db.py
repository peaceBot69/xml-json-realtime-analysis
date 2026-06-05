# storage/db.py — SQLite persistence layer

import sqlite3
import json
from datetime import datetime, timezone
from utils import get_logger
from config import DB_PATH

logger = get_logger("storage")


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with row_factory set."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS earthquakes (
            id          TEXT PRIMARY KEY,
            mag         REAL,
            place       TEXT,
            time        INTEGER,
            status      TEXT,
            alert       TEXT,
            tsunami     INTEGER DEFAULT 0,
            felt        INTEGER,
            sig         INTEGER,
            mag_type    TEXT,
            lat         REAL,
            lon         REAL,
            depth       REAL,
            source      TEXT,        -- 'json' or 'xml'
            inserted_at TEXT
        );

        CREATE TABLE IF NOT EXISTS fetch_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            fetched_at  TEXT,
            source      TEXT,        -- 'json' or 'xml'
            record_count INTEGER,
            parse_time_ms REAL,
            success     INTEGER
        );

        CREATE INDEX IF NOT EXISTS idx_earthquakes_mag  ON earthquakes(mag);
        CREATE INDEX IF NOT EXISTS idx_earthquakes_time ON earthquakes(time);
    """)

    conn.commit()
    conn.close()
    logger.info("Database initialized")


def insert_records(records: list[dict], source: str) -> int:
    """
    Insert list of earthquake records into DB.
    Skips duplicates (by id). Returns count inserted.
    """
    if not records:
        return 0

    conn = get_connection()
    cur = conn.cursor()
    inserted = 0
    now = datetime.now(timezone.utc).isoformat()

    for r in records:
        try:
            cur.execute("""
                INSERT OR IGNORE INTO earthquakes
                    (id, mag, place, time, status, alert, tsunami,
                     felt, sig, mag_type, lat, lon, depth, source, inserted_at)
                VALUES
                    (:id, :mag, :place, :time, :status, :alert, :tsunami,
                     :felt, :sig, :mag_type, :lat, :lon, :depth, :source, :inserted_at)
            """, {
                "id":          r.get("id", "unknown"),
                "mag":         r.get("mag"),
                "place":       r.get("place"),
                "time":        r.get("time"),
                "status":      r.get("status"),
                "alert":       r.get("alert"),
                "tsunami":     r.get("tsunami", 0),
                "felt":        r.get("felt"),
                "sig":         r.get("sig"),
                "mag_type":    r.get("magType"),
                "lat":         r.get("lat"),
                "lon":         r.get("lon"),
                "depth":       r.get("depth"),
                "source":      source,
                "inserted_at": now,
            })
            if cur.rowcount:
                inserted += 1
        except sqlite3.Error as e:
            logger.warning(f"Insert failed for {r.get('id')}: {e}")

    conn.commit()
    conn.close()
    logger.info(f"Inserted {inserted}/{len(records)} records from {source}")
    return inserted


def log_fetch(source: str, record_count: int, parse_time_ms: float, success: bool):
    """Log each fetch attempt to fetch_log table."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO fetch_log (fetched_at, source, record_count, parse_time_ms, success)
        VALUES (?, ?, ?, ?, ?)
    """, (datetime.now(timezone.utc).isoformat(), source, record_count, parse_time_ms, int(success)))
    conn.commit()
    conn.close()


def query_all(limit: int = 100) -> list[dict]:
    """Fetch all earthquake records, newest first."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM earthquakes ORDER BY time DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def query_by_magnitude(min_mag: float, max_mag: float = 10.0) -> list[dict]:
    """Fetch earthquakes within magnitude range."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM earthquakes WHERE mag BETWEEN ? AND ? ORDER BY mag DESC",
        (min_mag, max_mag)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def query_alerts() -> list[dict]:
    """Fetch all earthquakes that have an alert level."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM earthquakes WHERE alert IS NOT NULL ORDER BY mag DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_stats() -> dict:
    """Return summary stats from DB."""
    conn = get_connection()
    cur = conn.cursor()

    total      = cur.execute("SELECT COUNT(*) FROM earthquakes").fetchone()[0]
    avg_mag    = cur.execute("SELECT AVG(mag) FROM earthquakes").fetchone()[0]
    max_mag    = cur.execute("SELECT MAX(mag) FROM earthquakes").fetchone()[0]
    tsunamis   = cur.execute("SELECT COUNT(*) FROM earthquakes WHERE tsunami=1").fetchone()[0]
    json_count = cur.execute("SELECT COUNT(*) FROM earthquakes WHERE source='json'").fetchone()[0]
    xml_count  = cur.execute("SELECT COUNT(*) FROM earthquakes WHERE source='xml'").fetchone()[0]

    conn.close()
    return {
        "total":      total,
        "avg_mag":    round(avg_mag, 2) if avg_mag else 0,
        "max_mag":    max_mag,
        "tsunamis":   tsunamis,
        "json_count": json_count,
        "xml_count":  xml_count,
    }


def clear_db():
    """Delete all records — for testing only."""
    conn = get_connection()
    conn.execute("DELETE FROM earthquakes")
    conn.execute("DELETE FROM fetch_log")
    conn.commit()
    conn.close()
    logger.warning("Database cleared")
