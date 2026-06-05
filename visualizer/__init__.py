# visualizer/__init__.py — All matplotlib plots

import matplotlib
matplotlib.use("Agg")  # non-interactive backend, saves to file
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import os
from utils import get_logger

logger = get_logger("visualizer")
os.makedirs("data/plots", exist_ok=True)


def _save(fig, filename):
    path = f"data/plots/{filename}"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Plot saved → {path}")


# ─────────────────────────────────────────────
# PLOT 1 — Magnitude timeline
# ─────────────────────────────────────────────
def plot_magnitudes(df):
    """Line plot of earthquake magnitudes."""
    if df.empty or "mag" not in df.columns:
        logger.warning("No data for magnitude plot")
        return

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(range(len(df)), df["mag"], marker="o", linewidth=1.5,
            color="#2196F3", markersize=5, label="Magnitude")
    ax.axhline(y=5.0, color="red", linestyle="--", linewidth=1.2, label="Alert threshold (5.0)")
    ax.set_title("Earthquake Magnitudes — Real-Time Feed", fontsize=14, fontweight="bold")
    ax.set_xlabel("Event Index")
    ax.set_ylabel("Magnitude")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    _save(fig, "magnitudes.png")


# ─────────────────────────────────────────────
# PLOT 2 — Parse speed comparison
# ─────────────────────────────────────────────
def plot_parse_speed(json_times, xml_times):
    """Line plot comparing JSON vs XML parse times over benchmark cycles."""
    if not json_times or not xml_times:
        logger.warning("No benchmark data for parse speed plot")
        return

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Left — time series
    ax1.plot(json_times, color="#4CAF50", linewidth=1, label="JSON", alpha=0.8)
    ax1.plot(xml_times,  color="#F44336", linewidth=1, label="XML",  alpha=0.8)
    ax1.set_title("Parse Time Per Cycle (ms)", fontsize=13, fontweight="bold")
    ax1.set_xlabel("Cycle")
    ax1.set_ylabel("Time (ms)")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Right — bar chart of averages
    labels  = ["JSON", "XML"]
    means   = [np.mean(json_times), np.mean(xml_times)]
    colors  = ["#4CAF50", "#F44336"]
    bars    = ax2.bar(labels, means, color=colors, width=0.4, edgecolor="white")
    for bar, val in zip(bars, means):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.001,
                 f"{val:.3f}ms", ha="center", va="bottom", fontsize=11)
    ax2.set_title("Average Parse Time (ms)", fontsize=13, fontweight="bold")
    ax2.set_ylabel("Time (ms)")
    ax2.grid(True, alpha=0.3, axis="y")

    fig.suptitle("XML vs JSON — Parse Speed Benchmark", fontsize=15, fontweight="bold")
    fig.tight_layout()
    _save(fig, "parse_speed.png")


# ─────────────────────────────────────────────
# PLOT 3 — Anomalies highlighted
# ─────────────────────────────────────────────
def plot_anomalies(df, anomalies):
    """Scatter plot with anomalies highlighted in red."""
    if df.empty or "mag" not in df.columns:
        logger.warning("No data for anomaly plot")
        return

    anomaly_mags = {a["mag"] for a in anomalies}

    colors = ["#F44336" if m in anomaly_mags else "#2196F3"
              for m in df["mag"]]

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.scatter(range(len(df)), df["mag"], c=colors, s=60, zorder=3)
    ax.axhline(y=5.0, color="orange", linestyle="--", linewidth=1.2, label="Threshold (5.0)")
    ax.set_title("Anomaly Detection — Flagged Earthquakes", fontsize=14, fontweight="bold")
    ax.set_xlabel("Event Index")
    ax.set_ylabel("Magnitude")
    ax.grid(True, alpha=0.3)

    normal_patch  = mpatches.Patch(color="#2196F3", label="Normal")
    anomaly_patch = mpatches.Patch(color="#F44336", label=f"Anomaly ({len(anomalies)} flagged)")
    ax.legend(handles=[normal_patch, anomaly_patch, 
                        plt.Line2D([0],[0], color="orange", linestyle="--", label="Threshold")])

    # Annotate anomalies
    for a in anomalies:
        idx = df[df["mag"] == a["mag"]].index
        if len(idx) > 0:
            ax.annotate(f"M{a['mag']}", xy=(list(df.index).index(idx[0]), a["mag"]),
                        xytext=(5, 5), textcoords="offset points", fontsize=8, color="red")

    fig.tight_layout()
    _save(fig, "anomalies.png")


# ─────────────────────────────────────────────
# PLOT 4 — Magnitude histogram
# ─────────────────────────────────────────────
def plot_magnitude_histogram(df):
    """Histogram of magnitude distribution."""
    if df.empty or "mag" not in df.columns:
        logger.warning("No data for histogram")
        return

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(df["mag"], bins=15, color="#9C27B0", edgecolor="white", alpha=0.85)
    ax.axvline(x=5.0, color="red", linestyle="--", linewidth=1.5, label="Alert threshold (5.0)")
    ax.axvline(x=df["mag"].mean(), color="orange", linestyle="-",
               linewidth=1.5, label=f"Mean ({df['mag'].mean():.2f})")
    ax.set_title("Magnitude Distribution", fontsize=14, fontweight="bold")
    ax.set_xlabel("Magnitude")
    ax.set_ylabel("Frequency")
    ax.legend()
    ax.grid(True, alpha=0.3, axis="y")
    fig.tight_layout()
    _save(fig, "histogram.png")
