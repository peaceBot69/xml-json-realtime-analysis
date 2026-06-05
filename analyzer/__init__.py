# analyzer/__init__.py — Analysis, benchmarking, anomaly detection

import os
import numpy as np
import pandas as pd
from utils import get_logger
from config import (MAGNITUDE_ALERT_THRESHOLD, ZSCORE_THRESHOLD,
                    BENCHMARK_CYCLES, SAMPLE_JSON, SAMPLE_XML)

logger = get_logger("analyzer")


def analyze(records):
    """Compute basic stats. Returns (dataframe, stats_dict)"""
    if not records:
        logger.warning("No records to analyze")
        return pd.DataFrame(), {}

    df = pd.DataFrame(records)
    df["mag"] = pd.to_numeric(df["mag"], errors="coerce")
    df = df.dropna(subset=["mag"])

    stats = {
        "count":   len(df),
        "avg_mag": round(df["mag"].mean(), 3),
        "max_mag": round(df["mag"].max(), 3),
        "min_mag": round(df["mag"].min(), 3),
        "std_mag": round(df["mag"].std(), 3),
        "median":  round(df["mag"].median(), 3),
    }

    logger.info(f"Analysis done — {stats['count']} events, avg mag={stats['avg_mag']}")
    return df, stats


def compare_formats(json_time, xml_time):
    """Compare JSON vs XML parse speed and file sizes."""
    faster  = "JSON" if json_time < xml_time else "XML"
    diff_ms = abs(json_time - xml_time) * 1000

    json_size = os.path.getsize(SAMPLE_JSON) if os.path.exists(SAMPLE_JSON) else 0
    xml_size  = os.path.getsize(SAMPLE_XML)  if os.path.exists(SAMPLE_XML)  else 0

    return {
        "faster":       faster,
        "diff_ms":      round(diff_ms, 3),
        "json_time_ms": round(json_time * 1000, 3),
        "xml_time_ms":  round(xml_time  * 1000, 3),
        "json_size_kb": round(json_size / 1024, 2),
        "xml_size_kb":  round(xml_size  / 1024, 2),
        "smaller":      "JSON" if json_size < xml_size else "XML",
    }


def benchmark(json_data, xml_text, cycles=BENCHMARK_CYCLES):
    """Run N parse cycles, collect timing stats."""
    from parser.json_parser import parse_json
    from parser.xml_parser  import parse_xml

    logger.info(f"Benchmarking {cycles} cycles...")
    json_times, xml_times = [], []

    for _ in range(cycles):
        _, jt = parse_json(json_data)
        _, xt = parse_xml(xml_text)
        json_times.append(jt * 1000)
        xml_times.append(xt * 1000)

    j = np.array(json_times)
    x = np.array(xml_times)
    winner  = "JSON" if j.mean() < x.mean() else "XML"
    speedup = x.mean() / j.mean() if j.mean() > 0 else 1.0

    logger.info(f"Benchmark done — {winner} wins, {speedup:.1f}x faster")

    return {
        "json_times_ms": json_times,
        "xml_times_ms":  xml_times,
        "json_mean_ms":  round(float(j.mean()), 3),
        "json_std_ms":   round(float(j.std()),  3),
        "json_p95_ms":   round(float(np.percentile(j, 95)), 3),
        "json_p99_ms":   round(float(np.percentile(j, 99)), 3),
        "xml_mean_ms":   round(float(x.mean()), 3),
        "xml_std_ms":    round(float(x.std()),  3),
        "xml_p95_ms":    round(float(np.percentile(x, 95)), 3),
        "xml_p99_ms":    round(float(np.percentile(x, 99)), 3),
        "winner":        winner,
        "speedup":       round(speedup, 2),
        "cycles":        cycles,
    }


def detect_anomalies(records):
    """Flag earthquakes by threshold + z-score."""
    if not records:
        return []

    df = pd.DataFrame(records)
    df["mag"] = pd.to_numeric(df["mag"], errors="coerce")
    df = df.dropna(subset=["mag"])

    if df.empty:
        return []

    mean = df["mag"].mean()
    std  = df["mag"].std()
    anomalies, seen = [], set()

    for _, row in df.iterrows():
        mag   = row["mag"]
        eid   = row.get("id", "unknown")
        place = row.get("place", "Unknown")
        reason = None

        if mag >= MAGNITUDE_ALERT_THRESHOLD:
            reason = f"mag >= {MAGNITUDE_ALERT_THRESHOLD} (threshold)"
        elif std > 0:
            zscore = abs((mag - mean) / std)
            if zscore >= ZSCORE_THRESHOLD:
                reason = f"z-score={zscore:.2f} >= {ZSCORE_THRESHOLD}"

        if reason and eid not in seen:
            seen.add(eid)
            anomalies.append({
                "id":      eid,
                "mag":     mag,
                "place":   place,
                "reason":  reason,
                "depth":   row.get("depth"),
                "lat":     row.get("lat"),
                "lon":     row.get("lon"),
                "alert":   row.get("alert"),
                "tsunami": row.get("tsunami", 0),
            })
            logger.warning(f"ANOMALY: mag={mag} | {place} | {reason}")

    logger.info(f"Anomaly detection — {len(anomalies)} flagged")
    return anomalies
