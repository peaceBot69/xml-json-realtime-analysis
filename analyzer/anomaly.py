# analyzer/anomaly.py — Anomaly detection for earthquake data

import statistics
import math
from utils import get_logger
from config import MAGNITUDE_ALERT_THRESHOLD, ZSCORE_THRESHOLD

logger = get_logger("anomaly")


def detect_anomalies(records: list[dict]) -> dict:
    """
    Run all anomaly detectors on records.
    Returns {
        'threshold_anomalies': [...],
        'zscore_anomalies': [...],
        'tsunami_events': [...],
        'depth_anomalies': [...],
        'summary': {...}
    }
    """
    if not records:
        logger.warning("detect_anomalies called with empty records")
        return {}

    result = {
        "threshold_anomalies": detect_by_threshold(records),
        "zscore_anomalies":    detect_by_zscore(records),
        "tsunami_events":      detect_tsunami(records),
        "depth_anomalies":     detect_depth_anomalies(records),
    }

    total = len(set(
        r["id"] for group in result.values() for r in group
        if isinstance(r, dict) and "id" in r
    ))

    result["summary"] = {
        "total_records":           len(records),
        "unique_anomalous_events": total,
        "threshold_count":         len(result["threshold_anomalies"]),
        "zscore_count":            len(result["zscore_anomalies"]),
        "tsunami_count":           len(result["tsunami_events"]),
        "depth_anomaly_count":     len(result["depth_anomalies"]),
    }

    logger.info(
        f"Anomaly detection complete: "
        f"{result['summary']['threshold_count']} threshold, "
        f"{result['summary']['zscore_count']} z-score, "
        f"{result['summary']['tsunami_count']} tsunami"
    )
    return result


def detect_by_threshold(records: list[dict], threshold: float = MAGNITUDE_ALERT_THRESHOLD) -> list[dict]:
    """
    Flag records where magnitude exceeds threshold.
    Default threshold from config (5.0).
    """
    flagged = []
    for r in records:
        mag = r.get("mag")
        if mag is not None and mag >= threshold:
            flagged.append({
                **r,
                "anomaly_type":   "threshold",
                "anomaly_reason": f"Magnitude {mag} >= threshold {threshold}",
            })
    logger.info(f"Threshold detection: {len(flagged)} events >= M{threshold}")
    return flagged


def detect_by_zscore(records: list[dict], z_threshold: float = ZSCORE_THRESHOLD) -> list[dict]:
    """
    Flag records whose magnitude z-score exceeds threshold.
    Z-score = (mag - mean) / stdev
    """
    mags = [r["mag"] for r in records if r.get("mag") is not None]
    if len(mags) < 2:
        logger.warning("Not enough records for z-score calculation")
        return []

    mean  = statistics.mean(mags)
    stdev = statistics.stdev(mags)

    if stdev == 0:
        logger.warning("Zero stdev — all magnitudes identical")
        return []

    flagged = []
    for r in records:
        mag = r.get("mag")
        if mag is None:
            continue
        z = (mag - mean) / stdev
        if abs(z) >= z_threshold:
            flagged.append({
                **r,
                "anomaly_type":   "zscore",
                "z_score":        round(z, 3),
                "anomaly_reason": f"Z-score {round(z,3)} exceeds ±{z_threshold}",
            })

    logger.info(f"Z-score detection (mean={round(mean,2)}, stdev={round(stdev,2)}): {len(flagged)} anomalies")
    return flagged


def detect_tsunami(records: list[dict]) -> list[dict]:
    """Flag all records with tsunami=1."""
    flagged = [
        {**r, "anomaly_type": "tsunami", "anomaly_reason": "Tsunami warning triggered"}
        for r in records if r.get("tsunami") == 1
    ]
    logger.info(f"Tsunami detection: {len(flagged)} events")
    return flagged


def detect_depth_anomalies(records: list[dict], shallow_km: float = 10.0, deep_km: float = 300.0) -> list[dict]:
    """
    Flag unusually shallow (<10km) or deep (>300km) earthquakes.
    Both are seismologically significant.
    """
    flagged = []
    for r in records:
        depth = r.get("depth")
        if depth is None:
            continue
        if depth < shallow_km:
            flagged.append({
                **r,
                "anomaly_type":   "shallow_depth",
                "anomaly_reason": f"Depth {depth}km < {shallow_km}km (near-surface risk)",
            })
        elif depth > deep_km:
            flagged.append({
                **r,
                "anomaly_type":   "deep_focus",
                "anomaly_reason": f"Depth {depth}km > {deep_km}km (deep-focus earthquake)",
            })

    logger.info(f"Depth anomaly detection: {len(flagged)} events")
    return flagged


def score_severity(record: dict) -> float:
    """
    Compute a composite severity score [0–10] for a single record.
    Combines magnitude, depth, tsunami flag, and alert level.
    """
    score = 0.0
    mag = record.get("mag", 0) or 0

    # Magnitude component (0–6)
    score += min(mag, 9.0) * (6.0 / 9.0)

    # Tsunami bonus (+2)
    if record.get("tsunami") == 1:
        score += 2.0

    # Alert level bonus
    alert_bonus = {"green": 0.5, "yellow": 1.0, "orange": 1.5, "red": 2.0}
    score += alert_bonus.get(record.get("alert") or "", 0)

    # Depth penalty: shallow quakes more dangerous
    depth = record.get("depth")
    if depth is not None and depth < 10:
        score += 0.5

    return round(min(score, 10.0), 2)


def rank_by_severity(records: list[dict]) -> list[dict]:
    """Return records sorted by severity score, highest first."""
    scored = [{**r, "severity_score": score_severity(r)} for r in records]
    return sorted(scored, key=lambda r: r["severity_score"], reverse=True)
