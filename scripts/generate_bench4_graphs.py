#!/usr/bin/env python3
"""
Script to parse bench4 stdout log and generate performance graphs.

Parses Criterion benchmark output to extract timing data for:
- 1 name: Maximiliano
- Datasets: 1M and 10M rows
- 1 algorithm: regex_seq

Generates:
- 1 basic PNG graph per dataset: specificity vs time (ms)
- 1 detailed PNG graph per dataset: dual Y-axis with time, matches, error bars, throughput
- 1 JSON file per dataset with all parsed results
"""

import csv
import re
import json
import os
import numpy as np
from pathlib import Path
from matplotlib.lines import Line2D

# Configuration
BASE_DIR = "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks"
LOG_FILES = {
    "1m": f"{BASE_DIR}/final/bench4_maximiliano_1m.txt",
    "10m": f"{BASE_DIR}/final/bench4_maximiliano_10m.txt",
}
CSV_FILE = f"{BASE_DIR}/bench4_output_set_size.csv"
GRAPHS_DIR = f"{BASE_DIR}/final/graphs"
DATA_DIR = f"{BASE_DIR}/final/data"

NAME = "Maximiliano"
ALGORITHMS = ["regex_seq"]

# Colors
BLUE = "#1565c0"          # Line color (basic + detailed)
GREEN_BAR = "#81c784"     # Matches bars (detailed)
CYAN_BAR = "#81d4fa"      # Deviation bars (detailed)





def parse_time_value(time_str: str) -> float:
    """Convert time string like '45.954 µs' or '1.2345 ms' to milliseconds."""
    time_str = time_str.strip()
    if "µs" in time_str or "us" in time_str:
        return float(time_str.replace("µs", "").replace("us", "").strip()) / 1000.0
    elif "ms" in time_str:
        return float(time_str.replace("ms", "").strip())
    elif "s" in time_str:
        return float(time_str.replace("s", "").strip()) * 1000.0
    return float(time_str)


def parse_throughput_value(thrpt_str: str) -> float:
    """Convert throughput string like '21.664 Melem/s' to Melem/s."""
    thrpt_str = thrpt_str.strip()
    if "Melem/s" in thrpt_str:
        return float(thrpt_str.replace("Melem/s", "").strip())
    elif "Kelem/s" in thrpt_str:
        return float(thrpt_str.replace("Kelem/s", "").strip()) / 1000.0
    elif "Gelem/s" in thrpt_str:
        return float(thrpt_str.replace("Gelem/s", "").strip()) * 1000.0
    return float(thrpt_str.split()[0])


def parse_csv(csv_path: str) -> dict:
    """Parse bench4_output_set_size.csv for matches, min, max, mean, throughput."""
    results = {}

    if not os.path.exists(csv_path):
        print(f"WARNING: CSV file not found: {csv_path}")
        return results

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            dataset = row["dataset"]
            nombre = row["nombre"]
            prefix = row["prefijo"]
            prefix_len = len(prefix)
            full_name_len = len(nombre)
            specificity = round((prefix_len / full_name_len) * 100.0, 1)

            entry = {
                "prefix": prefix,
                "prefix_len": prefix_len,
                "full_name_len": full_name_len,
                "specificity": specificity,
                "matches": int(row["matches"]),
                "time_mean_ms": round(float(row["time_mean_ns"]) / 1_000_000.0, 4),
                "time_min_ms": round(float(row["time_min_ns"]) / 1_000_000.0, 4),
                "time_max_ms": round(float(row["time_max_ns"]) / 1_000_000.0, 4),
                "throughput_Melem_s": round(
                    float(row["throughput_elems_per_sec"]) / 1_000_000.0, 4
                ),
            }

            if nombre not in results:
                results[nombre] = {}
            if "regex_seq" not in results[nombre]:
                results[nombre]["regex_seq"] = []
            results[nombre]["regex_seq"].append(entry)

    # Sort each algorithm's data by specificity
    for nombre in results:
        for algo in results[nombre]:
            results[nombre][algo].sort(key=lambda x: x["specificity"])

    return results


def parse_log(log_path: str) -> dict:
    """Parse the bench4 log file and extract timing data."""
    results = {}

    # Pattern to match benchmark lines like:
    # bench4_regex_seq_1m_Maximiliano/regex_seq/M
    # bench4_regex_seq_10m_Maximiliano/regex_seq/M
    bench_pattern = re.compile(
        r"^bench4_regex_seq_\w+_Maximiliano/regex_seq/(.+)$"
    )

    with open(log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # Check if this is a benchmark identifier line
        match = bench_pattern.match(line)
        if match:
            prefix = match.group(1)

            # Look for time and thrpt in next few lines
            time_val = None
            thrpt_val = None

            for j in range(i + 1, min(i + 8, len(lines))):
                next_line = lines[j].strip()

                # Match time line: time: [45.954 µs 46.053 µs 46.159 µs]
                time_match = re.search(r"time:\s*\[([^\]]+)\]", next_line)
                if time_match:
                    time_parts = time_match.group(1).split()
                    if len(time_parts) >= 5:
                        time_val = parse_time_value(time_parts[2] + " " + time_parts[3])
                    elif len(time_parts) >= 2:
                        time_val = parse_time_value(time_parts[0] + " " + time_parts[1])

                # Match throughput line
                thrpt_match = re.search(r"thrpt:\s*\[([^\]]+)\]", next_line)
                if thrpt_match:
                    thrpt_parts = thrpt_match.group(1).split()
                    if len(thrpt_parts) >= 5:
                        thrpt_val = parse_throughput_value(thrpt_parts[2] + " " + thrpt_parts[3])
                    elif len(thrpt_parts) >= 2:
                        thrpt_val = parse_throughput_value(thrpt_parts[0] + " " + thrpt_parts[1])

                if time_val is not None and thrpt_val is not None:
                    break
                if next_line.startswith("Found ") and "outliers" in next_line:
                    break

            # Store result if we found valid data
            if time_val is not None and thrpt_val is not None:
                if NAME not in results:
                    results[NAME] = {}
                if "regex_seq" not in results[NAME]:
                    results[NAME]["regex_seq"] = []

                full_name_len = len(NAME)
                prefix_len = len(prefix)
                specificity = (prefix_len / full_name_len) * 100.0

                results[NAME]["regex_seq"].append({
                    "prefix": prefix,
                    "prefix_len": prefix_len,
                    "full_name_len": full_name_len,
                    "specificity": round(specificity, 1),
                    "time_ms": round(time_val, 4),
                    "throughput_Melem_s": round(thrpt_val, 4),
                })

        i += 1

    return results


def generate_graph(results: dict, graphs_dir: str, dataset_label: str):
    """Generate graph1: specificity vs time — solid blue line, round markers, no gradient."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("ERROR: matplotlib not found. Install with: pip install matplotlib")
        return []

    os.makedirs(graphs_dir, exist_ok=True)
    generated = []

    if NAME not in results:
        print(f"WARNING: No data for name '{NAME}', skipping graph.")
        return []

    fig, ax = plt.subplots(figsize=(10, 6))

    has_data = False

    for algo in ALGORITHMS:
        if algo not in results[NAME]:
            continue

        data = results[NAME][algo]
        if not data:
            continue

        # Sort by specificity
        data.sort(key=lambda x: x["specificity"])

        specificities = np.array([d["specificity"] for d in data])
        times = np.array([d["time_ms"] for d in data])

        # Solid blue line with round markers — no gradient
        ax.plot(
            specificities, times,
            color=BLUE, linestyle="-", marker="o",
            linewidth=2, markersize=6, zorder=3,
            label="Regex Secuencial",
        )

        # Create legend entry
        legend_handles = [
            Line2D(
                [0], [0], marker="o", color=BLUE,
                linestyle="-",
                label="Regex Secuencial", linewidth=2, markersize=6,
            )
        ]
        ax.legend(handles=legend_handles, loc="best", fontsize=10)

        has_data = True

    if not has_data:
        plt.close(fig)
        return []

    ax.set_xlabel("Especificidad (%)", fontsize=12)
    ax.set_ylabel("Tiempo (ms)", fontsize=12)
    ax.set_title(f"{NAME} - Dataset {dataset_label} (Regex Secuencial)", fontsize=14)
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, 105)

    plt.tight_layout()

    filename = f"{NAME}_{dataset_label}_regex_seq.png"
    filepath = os.path.join(graphs_dir, filename)
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)

    generated.append(filepath)
    print(f"Generated: {filepath}")

    return generated


def generate_detailed_graph(
    csv_data: dict, graphs_dir: str, dataset_label: str
):
    """Generate detailed graph: dual Y-axis with time line, matches bars,
    deviation error bars, and throughput labels."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("ERROR: matplotlib not found. Install with: pip install matplotlib")
        return []

    os.makedirs(graphs_dir, exist_ok=True)
    generated = []

    if NAME not in csv_data:
        print(f"WARNING: No CSV data for name '{NAME}', skipping detailed graph.")
        return []

    data = csv_data[NAME].get("regex_seq", [])
    if not data:
        print(f"WARNING: No regex_seq data for '{NAME}', skipping detailed graph.")
        return []

    specificities = np.array([d["specificity"] for d in data])
    times_mean = np.array([d["time_mean_ms"] for d in data])
    times_min = np.array([d["time_min_ms"] for d in data])
    times_max = np.array([d["time_max_ms"] for d in data])
    matches = np.array([d["matches"] for d in data])
    throughputs = np.array([d["throughput_Melem_s"] for d in data])

    fig, ax_time = plt.subplots(figsize=(12, 7))

    # --- Left Y-axis: Time (ms) — solid blue line with points ---
    ax_time.plot(
        specificities, times_mean,
        color=BLUE, linestyle="-", marker="o",
        linewidth=2, markersize=7, zorder=4,
        label="Tiempo (ms)",
    )

    # Deviation bars (min → mean and mean → max) in cyan
    yerr_low = times_mean - times_min
    yerr_high = times_max - times_mean
    ax_time.errorbar(
        specificities, times_mean,
        yerr=[yerr_low, yerr_high],
        fmt="none", ecolor=CYAN_BAR, elinewidth=2, capsize=4,
        capthick=1.5, zorder=3,
        label="Min/Max",
    )

    # Throughput labels (Melem/s) above each point
    for i, (spec, thrpt) in enumerate(zip(specificities, throughputs)):
        ax_time.annotate(
            f"{thrpt:.1f}",
            (spec, times_mean[i]),
            textcoords="offset points",
            xytext=(0, 10),
            ha="center", va="bottom",
            fontsize=8, color="black", fontweight="bold",
        )

    ax_time.set_xlabel("Especificidad (%)", fontsize=12)
    ax_time.set_ylabel("Tiempo (ms)", fontsize=12, color=BLUE)
    ax_time.tick_params(axis="y", labelcolor=BLUE)
    ax_time.set_xlim(0, 105)
    ax_time.grid(True, alpha=0.3, axis="x")

    # --- Right Y-axis: Matches — green bars ---
    ax_matches = ax_time.twinx()
    bar_width = 1.5  # narrow bars behind the line
    ax_matches.bar(
        specificities, matches,
        width=bar_width, color=GREEN_BAR, alpha=0.45,
        edgecolor="none", zorder=1,
        label="Matches",
    )
    ax_matches.set_ylabel("Matches", fontsize=12, color="#2e7d32")
    ax_matches.tick_params(axis="y", labelcolor="#2e7d32")

    # Format match counts with K/M suffix for readability
    max_matches = matches.max()
    if max_matches >= 1_000_000:
        ax_matches.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f"{x/1e6:.1f}M")
        )
    elif max_matches >= 1_000:
        ax_matches.yaxis.set_major_formatter(
            plt.FuncFormatter(lambda x, _: f"{x/1e3:.0f}K")
        )

    # --- Title ---
    ax_time.set_title(
        f"{NAME} - Dataset {dataset_label} (Detallado)", fontsize=14
    )

    # --- Combined legend ---
    handles_time, labels_time = ax_time.get_legend_handles_labels()
    handles_matches, labels_matches = ax_matches.get_legend_handles_labels()
    ax_time.legend(
        handles_time + handles_matches,
        labels_time + labels_matches,
        loc="upper center", fontsize=9, framealpha=0.9,
    )

    plt.tight_layout()

    filename = f"{NAME}_{dataset_label}_regex_seq_detailed.png"
    filepath = os.path.join(graphs_dir, filename)
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)

    generated.append(filepath)
    print(f"Generated: {filepath}")

    return generated


def save_json(results: dict, data_dir: str, dataset_label: str):
    """Save parsed results to JSON file."""
    os.makedirs(data_dir, exist_ok=True)

    # Sort data within each algorithm by specificity
    for name in results:
        for algo in results[name]:
            results[name][algo].sort(key=lambda x: x["specificity"])

    filepath = os.path.join(data_dir, f"bench4_{dataset_label}_results.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"Saved JSON: {filepath}")
    return filepath


def main():
    print("=" * 60)
    print("Bench4 Log Parser and Graph Generator")
    print("=" * 60)

    # Parse CSV (source of truth for matches, min, max, throughput)
    print(f"\nParsing CSV: {CSV_FILE}")
    csv_data = parse_csv(CSV_FILE)
    if csv_data:
        total_csv = sum(
            len(entries)
            for name in csv_data.values()
            for entries in name.values()
        )
        print(f"Parsed {total_csv} entries from CSV")
    else:
        print("WARNING: No CSV data — detailed graphs will be skipped.")

    all_generated = []

    for dataset_label, log_file in LOG_FILES.items():
        if not os.path.exists(log_file):
            print(f"\nWARNING: Log file not found: {log_file}, skipping.")
            continue

        print(f"\n{'='*60}")
        print(f"Processing dataset: {dataset_label}")
        print(f"{'='*60}")
        print(f"Parsing log file: {log_file}")

        results = parse_log(log_file)

        if not results:
            print(f"ERROR: No data parsed from {log_file}.")
            continue

        # Count entries
        total_entries = 0
        for name in results:
            for algo in results[name]:
                total_entries += len(results[name][algo])

        print(f"Parsed {total_entries} benchmark entries")

        # Generate basic graph
        print(f"\nGenerating basic graph for {dataset_label}...")
        generated = generate_graph(results, GRAPHS_DIR, dataset_label)
        all_generated.extend(generated)

        # Generate detailed graph (from CSV data)
        if csv_data:
            print(f"\nGenerating detailed graph for {dataset_label}...")
            detailed = generate_detailed_graph(csv_data, GRAPHS_DIR, dataset_label)
            all_generated.extend(detailed)

        # Save JSON
        print(f"\nSaving JSON for {dataset_label}...")
        save_json(results, DATA_DIR, dataset_label)

    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Graphs generated: {len(all_generated)}")
    for g in all_generated:
        print(f"  - {g}")
    print(f"JSON files saved to: {DATA_DIR}/")

    return 0


if __name__ == "__main__":
    exit(main())
