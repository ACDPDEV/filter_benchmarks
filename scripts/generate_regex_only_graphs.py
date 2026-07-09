#!/usr/bin/env python3
"""
Regex-only graphs: specificity vs time + output count vs time.
Dual Y-axis: left = time (ms), right = number of matches.
"""

import json
import os
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.cm import ScalarMappable

NAMES = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"]
DATASETS = ["pequeño", "mediano", "grande"]

DATA_DIR = "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks/final/data"
GRAPHS_DIR = "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks/final/graphs_regex_only"

# Throughput gradient colormap: dark blue → red → yellow
THROUGHPUT_CMAP = LinearSegmentedColormap.from_list(
    "throughput", ["#1a237e", "#c62828", "#f9a825"], N=256
)


def main():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("ERROR: matplotlib not found. Install with: pip install matplotlib")
        return 1

    os.makedirs(GRAPHS_DIR, exist_ok=True)

    # Load benchmark data (time)
    with open(os.path.join(DATA_DIR, "bench2_results.json"), "r") as f:
        bench_data = json.load(f)

    # Load output counts
    with open(os.path.join(DATA_DIR, "output_counts.json"), "r") as f:
        counts_data = json.load(f)

    generated = []

    for dataset in DATASETS:
        if dataset not in bench_data:
            print(f"WARNING: No benchmark data for '{dataset}'")
            continue
        if dataset not in counts_data:
            print(f"WARNING: No counts data for '{dataset}'")
            continue

        for name in NAMES:
            if name not in bench_data[dataset]:
                print(f"WARNING: No benchmark data for {name}/{dataset}")
                continue
            if "regex_seq" not in bench_data[dataset][name]:
                print(f"WARNING: No regex_seq for {name}/{dataset}")
                continue
            if name not in counts_data[dataset]["names"]:
                print(f"WARNING: No counts for {name}/{dataset}")
                continue

            # Benchmark data (time)
            bench_entries = bench_data[dataset][name]["regex_seq"]
            bench_map = {e["prefix"]: e for e in bench_entries}

            # Counts data
            count_entries = counts_data[dataset]["names"][name]["entries"]
            count_map = {e["prefix"]: e for e in count_entries}

            # Merge by prefix
            all_prefixes = sorted(bench_map.keys(), key=lambda p: len(p))
            full_name_len = counts_data[dataset]["names"][name]["full_name_len"]
            dataset_size = counts_data[dataset]["dataset_size"]

            specificities = []
            times = []
            counts = []
            thrpts = []

            for prefix in all_prefixes:
                if prefix in bench_map and prefix in count_map:
                    specificities.append(bench_map[prefix]["specificity"])
                    times.append(bench_map[prefix]["time_ms"])
                    counts.append(count_map[prefix]["count"])
                    thrpts.append(bench_map[prefix]["throughput_Melem_s"])

            if not specificities:
                print(f"WARNING: No matching data for {name}/{dataset}")
                continue

            specificities = np.array(specificities)
            times = np.array(times)
            counts = np.array(counts)
            thrpts = np.array(thrpts)

            # Create throughput normalization
            thrpt_min = thrpts.min()
            thrpt_max = thrpts.max()
            norm = Normalize(vmin=thrpt_min, vmax=thrpt_max)

            # Create graph
            fig, ax1 = plt.subplots(figsize=(10, 6))

            # Left Y-axis: Time — line colored by throughput gradient
            if len(specificities) >= 2:
                points = np.column_stack([specificities, times]).reshape(-1, 1, 2)
                segments = np.concatenate([points[:-1], points[1:]], axis=1)
                seg_thrpts = (thrpts[:-1] + thrpts[1:]) / 2.0

                lc = LineCollection(
                    segments, cmap=THROUGHPUT_CMAP, norm=norm,
                    linewidth=2, zorder=3
                )
                lc.set_array(seg_thrpts)
                ax1.add_collection(lc)

            # Markers colored by throughput
            sc = ax1.scatter(
                specificities, times, c=thrpts, cmap=THROUGHPUT_CMAP, norm=norm,
                s=48, zorder=4, edgecolors="white", linewidths=0.5, marker="o",
            )

            ax1.set_xlabel("Especificidad (%)", fontsize=12)
            ax1.set_ylabel("Tiempo (ms)", fontsize=12, color="#333333")
            ax1.tick_params(axis="y", labelcolor="#333333")
            ax1.set_xlim(0, 105)

            # Add colorbar for throughput
            sm = ScalarMappable(cmap=THROUGHPUT_CMAP, norm=norm)
            sm.set_array([])
            cbar = plt.colorbar(sm, ax=ax1, shrink=0.8, pad=0.02)
            cbar.set_label("Throughput (Melem/s)", fontsize=10)

            # Right Y-axis: Output count (pastel green bars)
            ax2 = ax1.twinx()
            ax2.bar(
                specificities, counts, width=5, alpha=0.65,
                color="#a5d6a7", edgecolor="none", zorder=0,
                label="# Resultados",
            )
            ax2.set_ylabel("# Resultados (matches)", fontsize=12, color="#2e7d32")
            ax2.tick_params(axis="y", labelcolor="#2e7d32")

            # Title
            ax1.set_title(
                f"Regex Secuencial - {name} - Dataset {dataset}\n"
                f"(tamaño dataset: {dataset_size:,} nombres)",
                fontsize=13,
            )

            # Legend
            legend_handles = [
                Line2D([0], [0], marker="o", color="gray", linestyle="-",
                       label="Tiempo (ms)", linewidth=2, markersize=6),
                Line2D([0], [0], marker="s", color="#a5d6a7", linestyle="None",
                       label="# Resultados", markersize=8),
            ]
            ax1.legend(handles=legend_handles, loc="best", fontsize=10)

            ax1.grid(True, alpha=0.3)

            plt.tight_layout()

            filename = f"{name}_{dataset}_regex_only.png"
            filepath = os.path.join(GRAPHS_DIR, filename)
            fig.savefig(filepath, dpi=150, bbox_inches="tight")
            plt.close(fig)
            generated.append(filepath)
            print(f"Generated: {filename}")

    print(f"\nTotal graphs: {len(generated)}")
    print(f"Saved to: {GRAPHS_DIR}")
    return 0


if __name__ == "__main__":
    exit(main())
