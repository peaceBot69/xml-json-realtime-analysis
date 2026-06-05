# analyzer/analyzer.py — Core analysis of earthquake records

import statistics
from utils import get_logger

logger = get_logger("analyzer")


def summarize(records: list[dict]) -> dict:
    """
    Full statistical summary of a list of earthquake records.
    """
    if not records:
        logger.warning("summarize called with empty records")
        return {}

    mags   = [r["mag"] for r in records if r.get("mag") is not None]
    depths = [r["depth"] for r in records if r.get("depth") is not None]

    summary = {
        "count":          len(records),
        "mag_min":        min(mags),
        "mag_max":        max(mags),
        "mag_mean":       round(statistics.mean(mags), 3),
        "mag_median":     round(statistics.median(mags), 3),
        "mag_stdev":      round(statistics.stdev(mags), 3) if len(mags) > 1 else 0.0,
        "depth_mean":     round(statistics.mean(depths), 3) if depths else None,
        "depth_max":      max(depths) if depths else None,
        "tsunami_count":  sum(1 for r in records if r.get("tsunami") == 1),
        "alert_counts":   _count_alerts(records),
        "status_counts":  _count_field(records, "status"),
        "mag_type_counts":_count_field(records, "magType"),
    }

    logger.info(
        f"Summary: {summary['count']} records | "
        f"mag {summary['mag_min']}–{summary['mag_max']} | "
        f"mean {summary['mag_mean']}"
    )
    return summary


def magnitude_distribution(records: list[dict]) -> dict:
    """
    Bucket magnitudes into standard seismic categories.
    Returns count per category.
    """
    buckets = {
        "micro (<2.0)":    0,
        "minor (2.0–3.9)": 0,
        "light (4.0–4.9)": 0,
        "moderate (5.0–5.9)": 0,
        "strong (6.0–6.9)": 0,
        "major (7.0+)":    0,
    }

    for r in records:
        mag = r.get("mag")
        if mag is None:
            continue
        if mag < 2.0:
            buckets["micro (<2.0)"] += 1
        elif mag < 4.0:
            buckets["minor (2.0–3.9)"] += 1
        elif mag < 5.0:
            buckets["light (4.0–4.9)"] += 1
        elif mag < 6.0:
            buckets["moderate (5.0–5.9)"] += 1
        elif mag < 7.0:
            buckets["strong (6.0–6.9)"] += 1
        else:
            buckets["major (7.0+)"] += 1

    return buckets


def compare_sources(json_records: list[dict], xml_records: list[dict]) -> dict:
    """
    Compare JSON-parsed vs XML-parsed records side by side.
    Useful for validating format parity.
    """
    json_mags = sorted([r["mag"] for r in json_records if r.get("mag")])
    xml_mags  = sorted([r["mag"] for r in xml_records  if r.get("mag")])

    return {
        "json_count":    len(json_records),
        "xml_count":     len(xml_records),
        "json_mag_mean": round(statistics.mean(json_mags), 3) if json_mags else None,
        "xml_mag_mean":  round(statistics.mean(xml_mags), 3)  if xml_mags  else None,
        "json_max_mag":  max(json_mags) if json_mags else None,
        "xml_max_mag":   max(xml_mags)  if xml_mags  else None,
        "count_match":   len(json_records) == len(xml_records),
    }


def top_n(records: list[dict], n: int = 5, by: str = "mag") -> list[dict]:
    """Return top N records sorted by a field (default: magnitude)."""
    valid = [r for r in records if r.get(by) is not None]
    return sorted(valid, key=lambda r: r[by], reverse=True)[:n]


# ── Helpers ────────────────────────────────────────────────────────────────────

def _count_alerts(records: list[dict]) -> dict:
    counts = {"green": 0, "yellow": 0, "orange": 0, "red": 0, "none": 0}
    for r in records:
        alert = r.get("alert")
        if alert in counts:
            counts[alert] += 1
        else:
            counts["none"] += 1
    return counts


def _count_field(records: list[dict], field: str) -> dict:
    counts = {}
    for r in records:
        val = str(r.get(field, "unknown"))
        counts[val] = counts.get(val, 0) + 1
    return counts
