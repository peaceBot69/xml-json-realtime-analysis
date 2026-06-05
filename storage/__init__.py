# storage/__init__.py — SQLite database operations

import sqlite3
import os
from datetime import datetime
from utils import get_logger
from config import DB_PATH

logger = get_logger("storage")


def init_db():
    """Create database and tables if not exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()

    # Table 1 — earthquake records
    cur.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id          TEXT PRIMARY KEY,
            mag         REAL,
            place       TEXT,
            depth       REAL,
            lat         REAL,
            lon         REAL,
            alert       TEXT,
            tsunami     INTEGER,
            status      TEXT,
            magType     TEXT,
            sig         INTEGER,
            fetched_at  TEXT
        )
    """)

    # Table 2 — parse times per poll
    cur.execute("""
        CREATE TABLE IF NOT EXISTS parse_times (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            json_ms     REAL,
            xml_ms      REAL,
            faster      TEXT,
            recorded_at TEXT
        )
    """)

    # Table 3 — anomalies
    cur.execute("""
        CREATE TABLE IF NOT EXISTS anomalies (
            id          TEXT,
            mag         REAL,
            place       TEXT,
            reason      TEXT,
            detected_at TEXT
        )
    """)

    conn.commit()
    conn.close()
    logger.info(f"Database ready — {DB_PATH}")


def save_records(records: list):
    """Save earthquake records to DB. Skips duplicates."""
    if not records:
        return

    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    now  = datetime.utcnow().isoformat()
    saved = 0

    for r in records:
        try:
            cur.execute("""
                INSERT OR IGNORE INTO records
                (id, mag, place, depth, lat, lon, alert,
                 tsunami, status, magType, sig, fetched_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                r.get("id"),
                r.get("mag"),
                r.get("place"),
                r.get("depth"),
                r.get("lat"),
                r.get("lon"),
                r.get("alert"),
                r.get("tsunami", 0),
                r.get("status"),
                r.get("magType"),
                r.get("sig"),
                now,
            ))
            saved += cur.rowcount
        except Exception as e:
            logger.warning(f"Failed to save record {r.get('id')}: {e}")

    conn.commit()
    conn.close()
    logger.info(f"Saved {saved}/{len(records)} records to DB")


def save_parse_times(json_time: float, xml_time: float):
    """Save one row of parse timing data."""
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    faster = "JSON" if json_time < xml_time else "XML"

    cur.execute("""
        INSERT INTO parse_times (json_ms, xml_ms, faster, recorded_at)
        VALUES (?, ?, ?, ?)
    """, (
        round(json_time * 1000, 4),
        round(xml_time  * 1000, 4),
        faster,
        datetime.utcnow().isoformat(),
    ))

    conn.commit()
    conn.close()
    logger.info(f"Saved parse times — JSON:{json_time*1000:.3f}ms XML:{xml_time*1000:.3f}ms")


def save_anomalies(anomalies: list):
    """Save detected anomalies to DB."""
    if not anomalies:
        return

    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    now  = datetime.utcnow().isoformat()

    for a in anomalies:
        cur.execute("""
            INSERT INTO anomalies (id, mag, place, reason, detected_at)
            VALUES (?, ?, ?, ?, ?)
        """, (a.get("id"), a.get("mag"), a.get("place"), a.get("reason"), now))

    conn.commit()
    conn.close()
    logger.info(f"Saved {len(anomalies)} anomalies to DB")


def get_all_records() -> list:
    """Fetch all saved records from DB."""
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute("SELECT * FROM records ORDER BY fetched_at DESC")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_parse_times() -> list:
    """Fetch all parse time history."""
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    cur.execute("SELECT json_ms, xml_ms, faster, recorded_at FROM parse_times ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return rows
