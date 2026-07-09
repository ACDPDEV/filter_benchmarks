#!/usr/bin/env python3
"""
Script to generate performance graphs from bench7 CSV output.

Reads bench7_output_set_size.csv and generates 3 graphs per dataset
(3 x 5 = 15 total graphs):

  Graph 1: Simple line
    X axis: prefix + specificity %
    Y axis: time_mean_ns

  Graph 2: Line + dual axis
    Primary Y: time_mean_ns (line)
    Secondary Y: matches (bar chart)

  Graph 3: Same as graph 2 + variance bars + throughput label + min/max band
    Primary Y: time_mean_ns (line) + time_std_dev_ns (error bars)
    Secondary Y: matches (bar chart)
    Annotations: throughput label "X.XX Melems/s", shaded min/max band

All graphs saved to graphs/ directory.
"""

import os
import csv
import numpy as np

# Configuration
BASE_DIR = "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks"
CSV_FILE = os.path.join(BASE_DIR, "bench7_output_set_size.csv")
GRAPHS_DIR = os.path.join(BASE_DIR, "graphs")

NAME = "Maximiliano"
NAME_LEN = len(NAME)  # 11

DATASETS = ["1k", "50k", "500k", "1m", "10m"]

# Colors
BLUE = "#1565c0"
RED = "#c62828"
TEAL = "#00897b"
GRAY = "#9e9e9e"
LIGHT_BLUE = "#bbdefb"

# Graph style
USE_AGG = True  # headless rendering


def load_csv(csv_path: str) -> dict:
    """Load CSV and group rows by dataset."""
    data = {}
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ds = row["dataset"]
            if ds not in data:
                data[ds] = []
            prefix = row["prefijo"]
            prefix_len = len(prefix)
            specificity = (prefix_len / NAME_LEN) * 100.0
            data[ds].append({
                "prefix": prefix,
                "prefix_len": prefix_len,
                "specificity": round(specificity, 1),
                "matches": int(row["matches"]),
                "time_mean_ns": float(row["time_mean_ns"]),
                "time_std_dev_ns": float(row["time_std_dev_ns"]),
                "time_median_ns": float(row["time_median_ns"]),
                "time_min_ns": float(row["time_min_ns"]),
                "time_max_ns": float(row["time_max_ns"]),
                "throughput_elems_per_sec": float(row["throughput_elems_per_sec"]),
            })
    # Sort each dataset by specificity
    for ds in data:
        data[ds].sort(key=lambda x: x["specificity"])
    return data


def generate_graph1(ds_label: str, rows: list, graphs_dir: str) -> str:
    """
    Graph 1: Simple line — X: prefix (specificity %), Y: time_mean_ns.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    specificities = [r["specificity"] for r in rows]
    times_ms = [r["time_mean_ns"] / 1_000_000.0 for r in rows]
    prefixes = [r["prefix"] for r in rows]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(
        specificities, times_ms,
        color=BLUE, linestyle="-", marker="o",
        linewidth=2, markersize=6, zorder=3,
        label="Regex Seq",
    )

    # Annotate prefix names at each point
    for spec, t, pfx in zip(specificities, times_ms, prefixes):
        ax.annotate(
            pfx,
            (spec, t),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=7,
            color=BLUE,
        )

    ax.set_xlabel("Prefix Specificity (%)", fontsize=12)
    ax.set_ylabel("Time (ms)", fontsize=12)
    ax.set_title(
        f"Maximiliano - Dataset {ds_label} - Regex Seq",
        fontsize=14,
    )
    ax.grid(True, alpha=0.3)
    ax.set_xlim(0, 105)
    ax.legend(loc="best", fontsize=10)
    plt.tight_layout()

    filepath = os.path.join(graphs_dir, f"bench7_{ds_label}_graph1.png")
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return filepath


def generate_graph2(ds_label: str, rows: list, graphs_dir: str) -> str:
    """
    Graph 2: Dual axis — primary Y: time_mean_ns (line), secondary Y: matches (bars).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    specificities = [r["specificity"] for r in rows]
    times_ms = [r["time_mean_ns"] / 1_000_000.0 for r in rows]
    matches = [r["matches"] for r in rows]
    prefixes = [r["prefix"] for r in rows]
    x = np.arange(len(rows))

    fig, ax1 = plt.subplots(figsize=(10, 6))

    # Bar chart for matches (secondary Y)
    ax2 = ax1.twinx()
    bar_width = 0.4
    bars = ax2.bar(
        x - bar_width / 2, matches, bar_width,
        color=LIGHT_BLUE, alpha=0.6, label="Matches", zorder=1,
    )
    ax2.set_ylabel("Matches Count", fontsize=12, color=GRAY)
    ax2.tick_params(axis="y", labelcolor=GRAY)

    # Line for time (primary Y)
    ax1.plot(
        x, times_ms,
        color=BLUE, linestyle="-", marker="o",
        linewidth=2, markersize=6, zorder=3,
        label="Regex Seq",
    )
    ax1.set_xlabel("Prefix (Specificity %)", fontsize=12)
    ax1.set_ylabel("Time (ms)", fontsize=12, color=BLUE)
    ax1.tick_params(axis="y", labelcolor=BLUE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(
        [f"{r['prefix']}\n{r['specificity']:.0f}%" for r in rows],
        fontsize=8,
    )

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="best", fontsize=10)

    ax1.set_title(
        f"Maximiliano - Dataset {ds_label} - Regex Seq",
        fontsize=14,
    )
    ax1.grid(True, alpha=0.3, axis="y")
    plt.tight_layout()

    filepath = os.path.join(graphs_dir, f"bench7_{ds_label}_graph2.png")
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return filepath


def generate_graph3(ds_label: str, rows: list, graphs_dir: str) -> str:
    """
    Graph 3: Dual axis + variance bars + throughput label + min/max band.
    Primary Y: time_mean_ns with std_dev error bars and min/max shaded band.
    Secondary Y: matches (bars).
    Annotations: throughput label per point.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    specificities = [r["specificity"] for r in rows]
    times_ns = [r["time_mean_ns"] for r in rows]
    times_ms = [t / 1_000_000.0 for t in times_ns]
    std_devs_ms = [r["time_std_dev_ns"] / 1_000_000.0 for r in rows]
    mins_ms = [r["time_min_ns"] / 1_000_000.0 for r in rows]
    maxs_ms = [r["time_max_ns"] / 1_000_000.0 for r in rows]
    matches = [r["matches"] for r in rows]
    throughputs = [r["throughput_elems_per_sec"] for r in rows]
    x = np.arange(len(rows))

    fig, ax1 = plt.subplots(figsize=(11, 6))

    # Bar chart for matches (secondary Y)
    ax2 = ax1.twinx()
    bar_width = 0.4
    ax2.bar(
        x - bar_width / 2, matches, bar_width,
        color=LIGHT_BLUE, alpha=0.5, label="Matches", zorder=1,
    )
    ax2.set_ylabel("Matches Count", fontsize=12, color=GRAY)
    ax2.tick_params(axis="y", labelcolor=GRAY)

    # Min/max shaded band (primary Y)
    ax1.fill_between(
        x, mins_ms, maxs_ms,
        alpha=0.1, color=BLUE, zorder=1,
        label="Min-Max Band",
    )

    # Line with error bars (primary Y)
    ax1.errorbar(
        x, times_ms, yerr=std_devs_ms,
        color=BLUE, linestyle="-", marker="o",
        linewidth=2, markersize=6, capsize=3, capthick=1.5,
        ecolor=RED, elinewidth=1.5,
        zorder=3,
        label="Regex Seq (mean +/- std)",
    )

    # Throughput labels
    for i, thrpt in enumerate(throughputs):
        thrpt_melem = thrpt / 1_000_000.0
        ax1.annotate(
            f"{thrpt_melem:.2f} Melem/s",
            (x[i], times_ms[i]),
            textcoords="offset points",
            xytext=(0, 12),
            ha="center",
            fontsize=7,
            color=TEAL,
            fontweight="bold",
        )

    ax1.set_xlabel("Prefix (Specificity %)", fontsize=12)
    ax1.set_ylabel("Time (ms)", fontsize=12, color=BLUE)
    ax1.tick_params(axis="y", labelcolor=BLUE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(
        [f"{r['prefix']}\n{r['specificity']:.0f}%" for r in rows],
        fontsize=8,
    )

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="best", fontsize=9)

    ax1.set_title(
        f"Maximiliano - Dataset {ds_label} - Regex Seq (Variance + Throughput)",
        fontsize=14,
    )
    ax1.grid(True, alpha=0.3, axis="y")
    plt.tight_layout()

    filepath = os.path.join(graphs_dir, f"bench7_{ds_label}_graph3.png")
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return filepath


def main():
    print("=" * 60)
    print("Bench7 Graph Generator")
    print("=" * 60)

    if not os.path.exists(CSV_FILE):
        print(f"ERROR: CSV file not found: {CSV_FILE}")
        print("Run bench7 first: cargo bench --bench bench7_regex_seq_full")
        return 1

    data = load_csv(CSV_FILE)
    os.makedirs(GRAPHS_DIR, exist_ok=True)

    total_graphs = 0

    for ds_label in DATASETS:
        if ds_label not in data:
            print(f"WARNING: No data for dataset '{ds_label}', skipping.")
            continue

        rows = data[ds_label]
        print(f"\nProcessing dataset: {ds_label} ({len(rows)} prefixes)")

        # Graph 1
        path1 = generate_graph1(ds_label, rows, GRAPHS_DIR)
        print(f"  Generated: {os.path.basename(path1)}")
        total_graphs += 1

        # Graph 2
        path2 = generate_graph2(ds_label, rows, GRAPHS_DIR)
        print(f"  Generated: {os.path.basename(path2)}")
        total_graphs += 1

        # Graph 3
        path3 = generate_graph3(ds_label, rows, GRAPHS_DIR)
        print(f"  Generated: {os.path.basename(path3)}")
        total_graphs += 1

    print(f"\n{'=' * 60}")
    print(f"Summary")
    print(f"{'=' * 60}")
    print(f"Total graphs generated: {total_graphs}")
    print(f"Output directory: {GRAPHS_DIR}/")

    return 0


if __name__ == "__main__":
    exit(main())
