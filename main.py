# main.py — Entry point. Ties all modules together.
# Run: python main.py

import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils                import get_logger
from config               import JSON_URL, XML_URL, SAMPLE_JSON, SAMPLE_XML
from fetcher.json_fetcher import fetch_json_once
from fetcher.xml_fetcher  import fetch_xml_once
from parser.json_parser   import parse_json, get_json_metadata
from parser.xml_parser    import parse_xml, get_xml_metadata
from validator            import quick_check_json, quick_check_xml
from analyzer             import analyze, compare_formats, benchmark, detect_anomalies
from storage              import init_db, save_records, save_parse_times
from visualizer           import plot_magnitudes, plot_parse_speed, plot_anomalies, plot_magnitude_histogram
from converter            import xml_to_json, json_to_xml, compare_sizes

logger = get_logger("main")


def init():
    logger.info("Initialising database...")
    init_db()
    os.makedirs("data", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    logger.info("Init complete.")


def fetch_data():
    print("\n[1/7] FETCHING DATA")
    json_data = fetch_json_once(JSON_URL)
    xml_text  = fetch_xml_once(XML_URL)

    if not json_data:
        logger.warning("Live JSON failed — using sample data")
        with open(SAMPLE_JSON) as f:
            json_data = json.load(f)

    if not xml_text:
        logger.warning("Live XML failed — using sample data")
        with open(SAMPLE_XML) as f:
            xml_text = f.read()

    return json_data, xml_text


def validate(json_data, xml_text):
    print("\n[2/7] VALIDATING")
    j_valid, j_errors = quick_check_json(json_data)
    x_valid, x_errors = quick_check_xml(xml_text)
    print(f"  JSON valid : {'YES' if j_valid else 'NO'} ({len(j_errors)} errors)")
    print(f"  XML  valid : {'YES' if x_valid else 'NO'} ({len(x_errors)} errors)")
    return j_valid, x_valid


def parse(json_data, xml_text):
    print("\n[3/7] PARSING")
    j_records, j_time = parse_json(json_data)
    x_records, x_time = parse_xml(xml_text)
    print(f"  JSON → {len(j_records)} records in {j_time*1000:.3f}ms")
    print(f"  XML  → {len(x_records)} records in {x_time*1000:.3f}ms")
    return j_records, j_time, x_records, x_time


def analyse(j_records, j_time, x_records, x_time):
    print("\n[4/7] ANALYSING")
    df, stats      = analyze(j_records)
    comparison     = compare_formats(j_time, x_time)
    anomalies      = detect_anomalies(j_records)

    print(f"  Events        : {stats['count']}")
    print(f"  Avg magnitude : {stats['avg_mag']:.2f}")
    print(f"  Max magnitude : {stats['max_mag']:.2f}")
    print(f"  Min magnitude : {stats['min_mag']:.2f}")
    print(f"  Anomalies     : {len(anomalies)}")
    print(f"  Faster format : {comparison['faster']}")

    for a in anomalies:
        print(f"    ALERT mag={a['mag']} | {a['place']} | {a['reason']}")

    return df, stats, anomalies, comparison


def run_benchmark(json_data, xml_text):
    print("\n[5/7] BENCHMARKING (100 cycles)")
    results = benchmark(json_data, xml_text)
    print(f"  JSON — mean={results['json_mean_ms']:.3f}ms  p95={results['json_p95_ms']:.3f}ms")
    print(f"  XML  — mean={results['xml_mean_ms']:.3f}ms  p95={results['xml_p95_ms']:.3f}ms")
    print(f"  {results['winner']} is {results['speedup']:.1f}x faster")
    return results


def run_conversion(json_data, xml_text):
    print("\n[6/7] FORMAT CONVERSION")
    converted_json = xml_to_json(xml_text)
    converted_xml  = json_to_xml(json_data)
    sizes          = compare_sizes(json_data, xml_text)
    print(f"  XML  → JSON : {len(str(converted_json))} chars")
    print(f"  JSON → XML  : {len(converted_xml)} chars")
    print(f"  Smaller format : {sizes['smaller']} ({sizes['json_kb']:.2f}KB vs {sizes['xml_kb']:.2f}KB)")


def save(j_records, j_time, x_time):
    save_records(j_records)
    save_parse_times(j_time, x_time)
    print(f"\n  Saved {len(j_records)} records + parse times to DB.")


def visualise(df, anomalies, bench_results):
    print("\n[7/7] VISUALISING — close each plot window to continue")
    plot_magnitudes(df)
    plot_anomalies(df, anomalies)
    plot_magnitude_histogram(df)
    plot_parse_speed(bench_results["json_times_ms"], bench_results["xml_times_ms"])


def main():
    print("\n" + "="*52)
    print("   XML vs JSON — Real-Time Data Analysis")
    print("="*52)

    init()
    json_data, xml_text                          = fetch_data()
    validate(json_data, xml_text)
    j_records, j_time, x_records, x_time        = parse(json_data, xml_text)
    df, stats, anomalies, comparison             = analyse(j_records, j_time, x_records, x_time)
    bench_results                                = run_benchmark(json_data, xml_text)
    run_conversion(json_data, xml_text)
    save(j_records, j_time, x_time)
    visualise(df, anomalies, bench_results)

    print("\n" + "="*52)
    print("   DONE. See logs/app.log for full detail.")
    print("="*52 + "\n")


if __name__ == "__main__":
    main()
