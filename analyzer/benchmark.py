# analyzer/benchmark.py — Benchmarking XML vs JSON parse speed

import time
import statistics
from utils import get_logger
from config import BENCHMARK_CYCLES

logger = get_logger("benchmark")


def benchmark_parser(parse_fn, data, cycles: int = BENCHMARK_CYCLES) -> dict:
    """
    Run parse_fn(data) N times and return timing stats.
    parse_fn must return (records, elapsed) — same signature as parse_json / parse_xml.
    """
    times = []

    for i in range(cycles):
        _, elapsed = parse_fn(data)
        times.append(elapsed * 1000)  # convert to ms

    result = {
        "cycles":    cycles,
        "mean_ms":   round(statistics.mean(times), 4),
        "median_ms": round(statistics.median(times), 4),
        "min_ms":    round(min(times), 4),
        "max_ms":    round(max(times), 4),
        "stdev_ms":  round(statistics.stdev(times), 4) if cycles > 1 else 0.0,
    }

    logger.info(
        f"Benchmark ({cycles} cycles): "
        f"mean={result['mean_ms']}ms | "
        f"min={result['min_ms']}ms | "
        f"max={result['max_ms']}ms"
    )
    return result


def compare_parsers(
    json_parse_fn,
    json_data: dict,
    xml_parse_fn,
    xml_text: str,
    cycles: int = BENCHMARK_CYCLES
) -> dict:
    """
    Benchmark both parsers and return comparison.
    Returns winner + speedup ratio.
    """
    logger.info(f"Benchmarking JSON parser ({cycles} cycles)...")
    json_stats = benchmark_parser(json_parse_fn, json_data, cycles)

    logger.info(f"Benchmarking XML parser ({cycles} cycles)...")
    xml_stats  = benchmark_parser(xml_parse_fn,  xml_text,  cycles)

    json_mean = json_stats["mean_ms"]
    xml_mean  = xml_stats["mean_ms"]

    if json_mean < xml_mean:
        winner  = "JSON"
        speedup = round(xml_mean / json_mean, 2)
    else:
        winner  = "XML"
        speedup = round(json_mean / xml_mean, 2)

    result = {
        "json": json_stats,
        "xml":  xml_stats,
        "winner":  winner,
        "speedup": speedup,
        "summary": f"{winner} is {speedup}x faster (mean: JSON={json_mean}ms vs XML={xml_mean}ms)"
    }

    logger.info(result["summary"])
    return result


def benchmark_validation(validate_json_fn, json_data, validate_xml_fn, xml_text, cycles: int = 50) -> dict:
    """Benchmark validation speed for both formats."""
    json_times = []
    xml_times  = []

    for _ in range(cycles):
        t = time.perf_counter()
        validate_json_fn(json_data)
        json_times.append((time.perf_counter() - t) * 1000)

        t = time.perf_counter()
        validate_xml_fn(xml_text)
        xml_times.append((time.perf_counter() - t) * 1000)

    return {
        "json_validate_mean_ms": round(statistics.mean(json_times), 4),
        "xml_validate_mean_ms":  round(statistics.mean(xml_times), 4),
    }
