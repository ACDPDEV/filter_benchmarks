#!/usr/bin/env python3
"""
Script to parse bench2 stdout log and generate performance graphs.

Parses Criterion benchmark output to extract timing data for:
- 5 names: Aldair, Edinson, Ahilton, Renzo, Maite
- 3 datasets: pequeno, mediano, grande
- 6 algorithms: regex_seq, regex_par, starts_with_seq, starts_with_par, contains_seq, contains_par

Generates:
- 15 PNG graphs (5 names × 3 datasets)
- JSON data file with all parsed results
"""

import re
import json
import os
import numpy as np
from pathlib import Path
from matplotlib.lines import Line2D

# Configuration
LOG_FILES = [
    "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks/final/bench2_all.txt",
]
GRAPHS_DIR = "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks/final/graphs"
DATA_DIR = "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks/final/data"

NAMES = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"]
DATASETS = ["pequeño", "mediano", "grande"]
ALGORITHMS = ["regex_seq", "regex_par", "starts_with_seq", "starts_with_par", "contains_seq", "contains_par"]

# Graph 1 colors: solid blue, clean and simple
BLUE = "#1565c0"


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


def parse_log(log_path: str) -> dict:
    """Parse the bench2 log file and extract timing data."""
    results = {}

    # Pattern to match benchmark lines like:
    # bench2_algoritmos_pequeno_Aldair/regex_seq/A
    bench_pattern = re.compile(
        r"^bench2_algoritmos_(\w+)_([^/]+)/(\w+)/(.+)$"
    )

    with open(log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # Check if this is a benchmark identifier line
        match = bench_pattern.match(line)
        if match:
            dataset = match.group(1)
            name = match.group(2)
            algorithm = match.group(3)
            prefix = match.group(4)

            # Look for time and thrpt in next few lines
            time_val = None
            thrpt_val = None

            for j in range(i + 1, min(i + 8, len(lines))):
                next_line = lines[j].strip()

                # Match time line: time: [45.954 µs 46.053 µs 46.159 µs]
                # Format is: value1 unit1 value2 unit2 value3 unit3
                time_match = re.search(r"time:\s*\[([^\]]+)\]", next_line)
                if time_match:
                    time_parts = time_match.group(1).split()
                    # Extract value-unit pairs, take middle value (index 2-3)
                    if len(time_parts) >= 5:
                        # Middle pair is at index 2 (value) and 3 (unit)
                        time_val = parse_time_value(time_parts[2] + " " + time_parts[3])
                    elif len(time_parts) >= 2:
                        time_val = parse_time_value(time_parts[0] + " " + time_parts[1])

                # Match throughput line: thrpt: [21.664 Melem/s 21.714 Melem/s 21.761 Melem/s]
                # Format is: value1 unit1 value2 unit2 value3 unit3
                thrpt_match = re.search(r"thrpt:\s*\[([^\]]+)\]", next_line)
                if thrpt_match:
                    thrpt_parts = thrpt_match.group(1).split()
                    # Extract value-unit pairs, take middle value (index 2-3)
                    if len(thrpt_parts) >= 5:
                        # Middle pair is at index 2 (value) and 3 (unit)
                        thrpt_val = parse_throughput_value(thrpt_parts[2] + " " + thrpt_parts[3])
                    elif len(thrpt_parts) >= 2:
                        thrpt_val = parse_throughput_value(thrpt_parts[0] + " " + thrpt_parts[1])

                # Stop if we hit the next benchmark or outlier info
                if time_val is not None and thrpt_val is not None:
                    break
                if next_line.startswith("Found ") and "outliers" in next_line:
                    break

            # Store result if we found valid data
            if time_val is not None and thrpt_val is not None:
                # Initialize nested dicts
                if dataset not in results:
                    results[dataset] = {}
                if name not in results[dataset]:
                    results[dataset][name] = {}
                if algorithm not in results[dataset][name]:
                    results[dataset][name][algorithm] = []

                # Calculate specificity
                full_name_len = len(name)
                prefix_len = len(prefix)
                specificity = (prefix_len / full_name_len) * 100.0

                results[dataset][name][algorithm].append({
                    "prefix": prefix,
                    "prefix_len": prefix_len,
                    "full_name_len": full_name_len,
                    "specificity": round(specificity, 1),
                    "time_ms": round(time_val, 4),
                    "throughput_Melem_s": round(thrpt_val, 4),
                })

        i += 1

    return results


def generate_graphs(results: dict, graphs_dir: str):
    """Generate graphs using matplotlib."""
    try:
        import matplotlib
        matplotlib.use("Agg")  # Non-interactive backend
        import matplotlib.pyplot as plt
    except ImportError:
        print("ERROR: matplotlib not found. Install with: pip install matplotlib")
        return

    os.makedirs(graphs_dir, exist_ok=True)

    # Line styles
    line_styles = {
        "regex_seq": "-",
        "regex_par": "--",
        "starts_with_seq": "-",
        "starts_with_par": "--",
        "contains_seq": "-",
        "contains_par": "--",
    }

    # Markers
    markers = {
        "regex_seq": "o",
        "regex_par": "o",
        "starts_with_seq": "s",
        "starts_with_par": "s",
        "contains_seq": "^",
        "contains_par": "^",
    }

    # Nice names for legend
    nice_names = {
        "regex_seq": "Regex Secuencial",
        "regex_par": "Regex Paralelo",
        "starts_with_seq": "Starts_with Secuencial",
        "starts_with_par": "Starts_with Paralelo",
        "contains_seq": "Contains Secuencial",
        "contains_par": "Contains Paralelo",
    }

    generated = []

    for dataset in DATASETS:
        if dataset not in results:
            print(f"WARNING: No data for dataset '{dataset}', skipping.")
            continue

        for name in NAMES:
            if name not in results[dataset]:
                print(f"WARNING: No data for name '{name}' in dataset '{dataset}', skipping.")
                continue

            # Collect all throughput values for normalization
            all_thrpts = []
            for algo in ALGORITHMS:
                if algo in results[dataset][name]:
                    for d in results[dataset][name][algo]:
                        all_thrpts.append(d["throughput_Melem_s"])

            if not all_thrpts:
                continue

            thrpt_min = min(all_thrpts)
            thrpt_max = max(all_thrpts)
            norm = create_throughput_norm(thrpt_min, thrpt_max)

            fig, ax = plt.subplots(figsize=(10, 6))

            has_data = False
            legend_handles = []

            for algo in ALGORITHMS:
                if algo not in results[dataset][name]:
                    continue

                data = results[dataset][name][algo]
                if not data:
                    continue

                # Sort by specificity
                data.sort(key=lambda x: x["specificity"])

                specificities = np.array([d["specificity"] for d in data])
                times = np.array([d["time_ms"] for d in data])
                thrpts = np.array([d["throughput_Melem_s"] for d in data])

                # Create line segments colored by throughput
                if len(specificities) >= 2:
                    points = np.column_stack([specificities, times]).reshape(-1, 1, 2)
                    segments = np.concatenate([points[:-1], points[1:]], axis=1)
                    seg_thrpts = (thrpts[:-1] + thrpts[1:]) / 2.0

                    lc = LineCollection(
                        segments, cmap=THROUGHPUT_CMAP, norm=norm,
                        linewidth=2, zorder=3
                    )
                    lc.set_array(seg_thrpts)
                    ax.add_collection(lc)

                # Add markers colored by throughput
                ax.scatter(
                    specificities, times, c=thrpts, cmap=THROUGHPUT_CMAP, norm=norm,
                    s=36, zorder=4, edgecolors="white", linewidths=0.5,
                    marker=markers[algo],
                )

                # Create legend entry (proxy artist)
                legend_handles.append(
                    Line2D(
                        [0], [0], marker=markers[algo], color="gray",
                        linestyle=line_styles[algo],
                        label=nice_names[algo], linewidth=2, markersize=6,
                    )
                )
                has_data = True

            if not has_data:
                plt.close(fig)
                continue

            # Add colorbar for throughput
            sm = ScalarMappable(cmap=THROUGHPUT_CMAP, norm=norm)
            sm.set_array([])
            cbar = plt.colorbar(sm, ax=ax, shrink=0.8, pad=0.02)
            cbar.set_label("Throughput (Melem/s)", fontsize=10)

            ax.set_xlabel("Especificidad (%)", fontsize=12)
            ax.set_ylabel("Tiempo (ms)", fontsize=12)
            ax.set_title(f"{name} - Dataset {dataset}", fontsize=14)
            ax.legend(handles=legend_handles, loc="best", fontsize=10)
            ax.grid(True, alpha=0.3)

            # Set x-axis to show percentages
            ax.set_xlim(0, 105)

            plt.tight_layout()

            filename = f"{name}_{dataset}.png"
            filepath = os.path.join(graphs_dir, filename)
            fig.savefig(filepath, dpi=150, bbox_inches="tight")
            plt.close(fig)

            generated.append(filepath)
            print(f"Generated: {filepath}")

    return generated


def save_json(results: dict, data_dir: str):
    """Save parsed results to JSON file."""
    os.makedirs(data_dir, exist_ok=True)

    # Sort data within each algorithm by specificity
    for dataset in results:
        for name in results[dataset]:
            for algo in results[dataset][name]:
                results[dataset][name][algo].sort(
                    key=lambda x: x["specificity"]
                )

    filepath = os.path.join(data_dir, "bench2_results.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"Saved JSON: {filepath}")
    return filepath


def main():
    print("=" * 60)
    print("Bench2 Log Parser and Graph Generator")
    print("=" * 60)

    # Parse all log files
    results = {}
    for log_file in LOG_FILES:
        if not os.path.exists(log_file):
            print(f"WARNING: Log file not found: {log_file}, skipping.")
            continue
        print(f"\nParsing log file: {log_file}")
        file_results = parse_log(log_file)
        # Merge results
        for dataset in file_results:
            if dataset not in results:
                results[dataset] = {}
            for name in file_results[dataset]:
                if name not in results[dataset]:
                    results[dataset][name] = {}
                for algo in file_results[dataset][name]:
                    if algo not in results[dataset][name]:
                        results[dataset][name][algo] = []
                    results[dataset][name][algo].extend(file_results[dataset][name][algo])

    if not results:
        print("ERROR: No data parsed from any log file.")
        return 1

    # Print summary
    total_entries = 0
    for dataset in results:
        for name in results[dataset]:
            for algo in results[dataset][name]:
                total_entries += len(results[dataset][name][algo])

    print(f"\nParsed {total_entries} benchmark entries")
    print(f"Datasets found: {sorted(results.keys())}")
    for dataset in sorted(results.keys()):
        print(f"  {dataset}: {sorted(results[dataset].keys())}")

    # Generate graphs
    print(f"\nGenerating graphs to: {GRAPHS_DIR}")
    generated = generate_graphs(results, GRAPHS_DIR)

    # Save JSON
    print(f"\nSaving JSON to: {DATA_DIR}")
    save_json(results, DATA_DIR)

    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Total benchmark entries parsed: {total_entries}")
    print(f"Graphs generated: {len(generated) if generated else 0}")
    print(f"JSON saved to: {DATA_DIR}/bench2_results.json")

    return 0


if __name__ == "__main__":
    exit(main())
