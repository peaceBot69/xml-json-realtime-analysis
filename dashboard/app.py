# dashboard/app.py — Streamlit dashboard (ties everything together)

import streamlit as st
import json
import sys
import os

# ── Path fix so imports work when run from project root ───────────────────────
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    JSON_URL, XML_URL, SAMPLE_JSON, SAMPLE_XML,
    MAGNITUDE_ALERT_THRESHOLD, BENCHMARK_CYCLES
)
from fetcher.json_fetcher  import fetch_json_once
from fetcher.xml_fetcher   import fetch_xml_once
from parser.json_parser    import parse_json, get_json_metadata
from parser.xml_parser     import parse_xml, get_xml_metadata
from analyzer.analyzer     import summarize, magnitude_distribution, compare_sources, top_n
from analyzer.benchmark    import compare_parsers
from analyzer.anomaly      import detect_anomalies, rank_by_severity
from converter.converter   import compare_sizes, json_to_xml, xml_to_json
from storage.db            import init_db, insert_records, get_stats, query_all
from visualizer.plots      import (
    plot_magnitude_distribution,
    plot_mag_vs_depth,
    plot_benchmark,
    plot_anomaly_severity,
    plot_size_comparison,
)

# ── Page Config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="XML vs JSON — Earthquake Analyser",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar ───────────────────────────────────────────────────────────────────

st.sidebar.title("⚙️ Controls")
data_source = st.sidebar.radio(
    "Data Source",
    ["Live API (USGS)", "Sample Files (offline)"],
    index=1,
)
benchmark_cycles = st.sidebar.slider("Benchmark Cycles", 10, 200, BENCHMARK_CYCLES, 10)
mag_threshold    = st.sidebar.slider("Anomaly Mag Threshold", 3.0, 8.0, MAGNITUDE_ALERT_THRESHOLD, 0.1)
run_btn          = st.sidebar.button("🚀 Run Analysis", use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.caption("Project: Demonstration of uses of XML and JSON format for real time data analysis")

# ── Header ────────────────────────────────────────────────────────────────────

st.title("🌍 XML vs JSON — Earthquake Real-Time Analyser")
st.markdown(
    "Fetches USGS earthquake data in **both formats simultaneously**, "
    "parses, validates, stores, benchmarks, detects anomalies, and visualises."
)
st.markdown("---")

# ── Main Logic ────────────────────────────────────────────────────────────────

if not run_btn:
    st.info("👈 Configure options in the sidebar, then click **Run Analysis**.")
    st.stop()

# ── 1. Fetch ──────────────────────────────────────────────────────────────────

with st.spinner("Fetching data..."):
    if data_source == "Live API (USGS)":
        json_data = fetch_json_once(JSON_URL)
        xml_text  = fetch_xml_once(XML_URL)
    else:
        with open(SAMPLE_JSON) as f:
            json_data = json.load(f)
        with open(SAMPLE_XML, encoding="utf-8") as f:
            xml_text = f.read()

if not json_data or not xml_text:
    st.error("❌ Failed to load data. Check your connection or sample files.")
    st.stop()

st.success("✅ Data loaded")

# ── 2. Parse ──────────────────────────────────────────────────────────────────

with st.spinner("Parsing..."):
    json_records, json_parse_time = parse_json(json_data)
    xml_records,  xml_parse_time  = parse_xml(xml_text)
    json_meta = get_json_metadata(json_data)
    xml_meta  = get_xml_metadata(xml_text)

col1, col2, col3, col4 = st.columns(4)
col1.metric("JSON Records",    len(json_records))
col2.metric("XML Records",     len(xml_records))
col3.metric("JSON Parse (ms)", f"{json_parse_time*1000:.3f}")
col4.metric("XML Parse (ms)",  f"{xml_parse_time*1000:.3f}")

st.markdown("---")

# ── 3. DB Storage ─────────────────────────────────────────────────────────────

with st.spinner("Saving to database..."):
    init_db()
    j_ins = insert_records(json_records, "json")
    x_ins = insert_records(xml_records,  "xml")
    db_stats = get_stats()

with st.expander("🗄️ Database Stats"):
    dcol1, dcol2, dcol3, dcol4 = st.columns(4)
    dcol1.metric("Total Stored",  db_stats["total"])
    dcol2.metric("Avg Magnitude", db_stats["avg_mag"])
    dcol3.metric("Max Magnitude", db_stats["max_mag"])
    dcol4.metric("Tsunami Events", db_stats["tsunamis"])

# ── 4. Analysis ───────────────────────────────────────────────────────────────

st.subheader("📊 Statistical Summary")

summary = summarize(json_records)
dist    = magnitude_distribution(json_records)
src_cmp = compare_sources(json_records, xml_records)

scol1, scol2, scol3, scol4, scol5 = st.columns(5)
scol1.metric("Count",      summary.get("count"))
scol2.metric("Min Mag",    summary.get("mag_min"))
scol3.metric("Max Mag",    summary.get("mag_max"))
scol4.metric("Mean Mag",   summary.get("mag_mean"))
scol5.metric("Tsunamis",   summary.get("tsunami_count"))

tab1, tab2 = st.tabs(["Magnitude Distribution", "Format Comparison"])

with tab1:
    fig_dist = plot_magnitude_distribution(dist)
    st.pyplot(fig_dist)

with tab2:
    cmp_cols = st.columns(3)
    cmp_cols[0].metric("JSON Count",    src_cmp["json_count"])
    cmp_cols[1].metric("XML Count",     src_cmp["xml_count"])
    cmp_cols[2].metric("Counts Match?", "✅" if src_cmp["count_match"] else "❌")
    cmp_cols[0].metric("JSON Mean Mag", src_cmp["json_mag_mean"])
    cmp_cols[1].metric("XML Mean Mag",  src_cmp["xml_mag_mean"])

st.markdown("---")

# ── 5. Depth vs Magnitude ────────────────────────────────────────────────────

st.subheader("🔵 Magnitude vs Depth")
fig_depth = plot_mag_vs_depth(json_records)
st.pyplot(fig_depth)

st.markdown("---")

# ── 6. Anomaly Detection ──────────────────────────────────────────────────────

st.subheader("⚠️ Anomaly Detection")

anomalies = detect_anomalies(json_records)
ranked    = rank_by_severity(json_records)
asum      = anomalies.get("summary", {})

acol1, acol2, acol3, acol4 = st.columns(4)
acol1.metric("Threshold Anomalies", asum.get("threshold_count", 0))
acol2.metric("Z-Score Anomalies",   asum.get("zscore_count", 0))
acol3.metric("Tsunami Events",      asum.get("tsunami_count", 0))
acol4.metric("Depth Anomalies",     asum.get("depth_anomaly_count", 0))

fig_sev = plot_anomaly_severity(ranked)
st.pyplot(fig_sev)

with st.expander("🔺 Threshold Anomalies (raw)"):
    if anomalies["threshold_anomalies"]:
        st.json(anomalies["threshold_anomalies"])
    else:
        st.write("None found above threshold.")

st.markdown("---")

# ── 7. Benchmark ──────────────────────────────────────────────────────────────

st.subheader("⚡ Parse Speed Benchmark")

with st.spinner(f"Running {benchmark_cycles} benchmark cycles..."):
    from parser.json_parser import parse_json as pj
    from parser.xml_parser  import parse_xml  as px
    bench = compare_parsers(pj, json_data, px, xml_text, benchmark_cycles)

st.success(bench["summary"])
fig_bench = plot_benchmark(bench)
st.pyplot(fig_bench)

st.markdown("---")

# ── 8. Format Conversion + Size ───────────────────────────────────────────────

st.subheader("🔄 Format Conversion & Size Comparison")

with st.spinner("Converting and comparing sizes..."):
    sizes = compare_sizes(json_data, xml_text)

fig_size = plot_size_comparison(sizes)
st.pyplot(fig_size)

szc1, szc2, szc3 = st.columns(3)
szc1.metric("JSON Compact (KB)", sizes["json_kb"])
szc2.metric("XML Original (KB)", sizes["xml_kb"])
szc3.metric("Size Ratio (XML/JSON)", sizes["size_ratio"])

with st.expander("🔁 Convert: JSON → XML preview"):
    xml_out = json_to_xml(json_data)
    st.code(xml_out[:2000] + "\n...", language="xml")

with st.expander("🔁 Convert: XML → JSON preview"):
    json_out = xml_to_json(xml_text)
    st.json({k: v for k, v in list(json_out.items())[:3]})

st.markdown("---")

# ── 9. Top Earthquakes Table ──────────────────────────────────────────────────

st.subheader("🏆 Top 5 Earthquakes by Magnitude")

top5 = top_n(json_records, n=5)
for i, r in enumerate(top5, 1):
    alert_emoji = {"green": "🟢", "yellow": "🟡", "orange": "🟠", "red": "🔴"}.get(r.get("alert") or "", "⚪")
    tsunami_tag = "🌊 TSUNAMI" if r.get("tsunami") == 1 else ""
    st.markdown(
        f"**{i}. M{r['mag']} — {r.get('place', r.get('title', 'Unknown'))}**  "
        f"{alert_emoji} Alert: `{r.get('alert') or 'none'}` | "
        f"Depth: `{r.get('depth')}km` | "
        f"{tsunami_tag}"
    )

st.markdown("---")
st.caption("Built with Python · USGS Earthquake API · XML + JSON · SQLite · Matplotlib · Streamlit")
