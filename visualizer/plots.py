# visualizer/plots.py — Matplotlib plots for earthquake analysis

import matplotlib
matplotlib.use("Agg")  # non-interactive backend (safe for Streamlit)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from utils import get_logger

logger = get_logger("visualizer")

ALERT_COLORS = {
    "green":  "#2ecc71",
    "yellow": "#f1c40f",
    "orange": "#e67e22",
    "red":    "#e74c3c",
    "none":   "#95a5a6",
}


# ── 1. Magnitude Distribution Bar Chart ───────────────────────────────────────

def plot_magnitude_distribution(distribution: dict, save_path: str = None) -> plt.Figure:
    """Bar chart of earthquake counts per magnitude category."""
    labels = list(distribution.keys())
    values = list(distribution.values())

    colors = ["#3498db", "#2ecc71", "#f1c40f", "#e67e22", "#e74c3c", "#8e44ad"]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(labels, values, color=colors[:len(labels)], edgecolor="white", linewidth=0.8)

    for bar, val in zip(bars, values):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05,
                    str(val), ha="center", va="bottom", fontsize=11, fontweight="bold", color="white")

    ax.set_title("Earthquake Magnitude Distribution", fontsize=15, fontweight="bold", color="white", pad=15)
    ax.set_xlabel("Magnitude Category", fontsize=11, color="#cccccc")
    ax.set_ylabel("Count", fontsize=11, color="#cccccc")
    ax.tick_params(colors="#cccccc")
    ax.set_facecolor("#1e1e2e")
    fig.patch.set_facecolor("#13131f")
    for spine in ax.spines.values():
        spine.set_edgecolor("#444466")

    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info(f"Saved magnitude distribution → {save_path}")
    return fig


# ── 2. Magnitude vs Depth Scatter ─────────────────────────────────────────────

def plot_mag_vs_depth(records: list[dict], save_path: str = None) -> plt.Figure:
    """Scatter plot: magnitude on X, depth on Y, colored by alert level."""
    mags   = [r["mag"]   for r in records if r.get("mag")   is not None and r.get("depth") is not None]
    depths = [r["depth"] for r in records if r.get("mag")   is not None and r.get("depth") is not None]
    alerts = [r.get("alert") or "none" for r in records if r.get("mag") is not None and r.get("depth") is not None]
    colors = [ALERT_COLORS.get(a, ALERT_COLORS["none"]) for a in alerts]

    fig, ax = plt.subplots(figsize=(9, 6))
    scatter = ax.scatter(mags, depths, c=colors, s=120, edgecolors="white", linewidths=0.5, alpha=0.85, zorder=3)

    ax.invert_yaxis()  # deeper = further down
    ax.set_title("Magnitude vs Depth", fontsize=15, fontweight="bold", color="white", pad=15)
    ax.set_xlabel("Magnitude", fontsize=11, color="#cccccc")
    ax.set_ylabel("Depth (km)", fontsize=11, color="#cccccc")
    ax.tick_params(colors="#cccccc")
    ax.set_facecolor("#1e1e2e")
    fig.patch.set_facecolor("#13131f")
    for spine in ax.spines.values():
        spine.set_edgecolor("#444466")
    ax.grid(True, color="#333355", linestyle="--", linewidth=0.5)

    # Legend
    patches = [mpatches.Patch(color=c, label=k) for k, c in ALERT_COLORS.items()]
    ax.legend(handles=patches, title="Alert", facecolor="#1e1e2e",
              labelcolor="white", title_fontsize=9, fontsize=8)

    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info(f"Saved mag vs depth → {save_path}")
    return fig


# ── 3. JSON vs XML Parse Speed Comparison ─────────────────────────────────────

def plot_benchmark(benchmark_result: dict, save_path: str = None) -> plt.Figure:
    """Grouped bar chart comparing JSON vs XML parse performance."""
    metrics = ["mean_ms", "median_ms", "min_ms", "max_ms"]
    labels  = ["Mean", "Median", "Min", "Max"]

    json_vals = [benchmark_result["json"][m] for m in metrics]
    xml_vals  = [benchmark_result["xml"][m]  for m in metrics]

    x = np.arange(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(9, 5))
    b1 = ax.bar(x - width/2, json_vals, width, label="JSON", color="#3498db", edgecolor="white", linewidth=0.6)
    b2 = ax.bar(x + width/2, xml_vals,  width, label="XML",  color="#e74c3c", edgecolor="white", linewidth=0.6)

    for bar in list(b1) + list(b2):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.001,
                f"{bar.get_height():.3f}", ha="center", va="bottom", fontsize=8, color="white")

    winner  = benchmark_result.get("winner", "?")
    speedup = benchmark_result.get("speedup", "?")
    ax.set_title(f"Parse Speed: JSON vs XML  |  {winner} is {speedup}x faster",
                 fontsize=13, fontweight="bold", color="white", pad=15)
    ax.set_ylabel("Time (ms)", fontsize=11, color="#cccccc")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, color="#cccccc")
    ax.tick_params(colors="#cccccc")
    ax.legend(facecolor="#1e1e2e", labelcolor="white")
    ax.set_facecolor("#1e1e2e")
    fig.patch.set_facecolor("#13131f")
    for spine in ax.spines.values():
        spine.set_edgecolor("#444466")
    ax.grid(axis="y", color="#333355", linestyle="--", linewidth=0.5)

    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info(f"Saved benchmark chart → {save_path}")
    return fig


# ── 4. Anomaly Severity Ranked Bar ────────────────────────────────────────────

def plot_anomaly_severity(ranked_records: list[dict], top_n: int = 10, save_path: str = None) -> plt.Figure:
    """Horizontal bar chart of top N records by severity score."""
    top = ranked_records[:top_n]
    labels = [r.get("place", r.get("id", "?"))[:30] for r in top]
    scores = [r.get("severity_score", 0) for r in top]
    colors = [ALERT_COLORS.get(r.get("alert") or "none", ALERT_COLORS["none"]) for r in top]

    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(labels[::-1], scores[::-1], color=colors[::-1], edgecolor="white", linewidth=0.5)

    for bar, score in zip(bars, scores[::-1]):
        ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                f"{score:.1f}", va="center", fontsize=9, color="white")

    ax.set_title(f"Top {top_n} Events by Severity Score", fontsize=14, fontweight="bold", color="white", pad=15)
    ax.set_xlabel("Severity Score (0–10)", fontsize=11, color="#cccccc")
    ax.set_xlim(0, 11)
    ax.tick_params(colors="#cccccc")
    ax.set_facecolor("#1e1e2e")
    fig.patch.set_facecolor("#13131f")
    for spine in ax.spines.values():
        spine.set_edgecolor("#444466")
    ax.grid(axis="x", color="#333355", linestyle="--", linewidth=0.5)

    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info(f"Saved anomaly severity chart → {save_path}")
    return fig


# ── 5. Size Comparison Donut ──────────────────────────────────────────────────

def plot_size_comparison(size_result: dict, save_path: str = None) -> plt.Figure:
    """Side-by-side donut showing JSON vs XML byte size."""
    json_kb = size_result.get("json_kb", 0)
    xml_kb  = size_result.get("xml_kb", 0)

    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    fig.patch.set_facecolor("#13131f")

    for ax, label, kb, color in zip(
        axes,
        ["JSON (compact)", "XML"],
        [json_kb, xml_kb],
        ["#3498db", "#e74c3c"]
    ):
        wedge_data = [kb, max(xml_kb * 1.5 - kb, 0.01)]
        ax.pie(wedge_data, startangle=90, colors=[color, "#2a2a3e"],
               wedgeprops=dict(width=0.45, edgecolor="#13131f"))
        ax.text(0, 0, f"{kb:.2f}\nKB", ha="center", va="center",
                fontsize=13, fontweight="bold", color="white")
        ax.set_title(label, color="white", fontsize=11, pad=8)

    ratio = size_result.get("size_ratio", "?")
    fig.suptitle(f"File Size: JSON vs XML  (ratio {ratio}x)", fontsize=14,
                 fontweight="bold", color="white", y=1.02)

    plt.tight_layout()
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.info(f"Saved size comparison → {save_path}")
    return fig
