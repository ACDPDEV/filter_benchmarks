#!/usr/bin/env python3
"""
Generate graph3 images: specificity vs time with error bars, shaded min-max range,
and match count bars. Uses bench5 CSV data and bench4 log files.

Generates:
- 15 individual bench5 PNGs (5 names × 3 datasets)
- 2 bench4 PNGs (1m, 10m for Maximiliano)
- 1 composite PNG (all 17 plots in a grid)
"""

import csv
import re
import os
import math
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.cm import ScalarMappable

# ── Configuration ──────────────────────────────────────────────────────────────
BASE_DIR = "/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks"
BENCH5_CSV = f"{BASE_DIR}/bench5_output_set_size.csv"
BENCH4_LOGS = {
    "1m": f"{BASE_DIR}/final/bench4_maximiliano_1m.txt",
    "10m": f"{BASE_DIR}/final/bench4_maximiliano_10m.txt",
}
GRAPHS_DIR = f"{BASE_DIR}/graphs"

NAMES = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"]
DATASETS = ["pequeño", "mediano", "grande"]
NAME_LEN = {n: len(n) for n in NAMES}
NAME_LEN["Maximiliano"] = len("Maximiliano")

# Throughput gradient colormap: dark blue → red → yellow
THROUGHPUT_CMAP = LinearSegmentedColormap.from_list(
    "throughput", ["#1a237e", "#c62828", "#f9a825"], N=256
)

# Consistent colors
BLUE = "#1565c0"           # Solid blue for graph1/graph2 time line
SHADE_COLOR = "#b3e5fc"   # Light cyan for min-max band
MATCH_COLOR = "#a5d6a7"   # Pastel green for match bars
BLACK = "#000000"          # Axis labels and ticks for graph3


# ── Bench5 CSV parser ──────────────────────────────────────────────────────────
def parse_bench5_csv(csv_path: str) -> dict:
    """
    Returns: {dataset: {name: [{prefix, specificity, time_ms, std_ms, min_ms, max_ms, matches, thrpt}, ...]}}
    """
    results = {}
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            ds = row["dataset"]
            name = row["nombre"]
            prefix = row["prefijo"]
            full_len = NAME_LEN[name]
            specificity = (len(prefix) / full_len) * 100.0

            time_mean_ms = float(row["time_mean_ns"]) / 1e6
            time_std_ms = float(row["time_std_dev_ns"]) / 1e6
            time_min_ms = float(row["time_min_ns"]) / 1e6
            time_max_ms = float(row["time_max_ns"]) / 1e6
            matches = int(row["matches"])
            thrpt = float(row["throughput_elems_per_sec"])

            results.setdefault(ds, {}).setdefault(name, []).append({
                "prefix": prefix,
                "specificity": round(specificity, 1),
                "time_ms": time_mean_ms,
                "std_ms": time_std_ms,
                "min_ms": time_min_ms,
                "max_ms": time_max_ms,
                "matches": matches,
                "thrpt": thrpt,
            })

    # Sort each name's entries by specificity
    for ds in results:
        for name in results[ds]:
            results[ds][name].sort(key=lambda e: e["specificity"])

    return results


# ── Bench4 log parser ──────────────────────────────────────────────────────────
def parse_time_value(time_str: str) -> float:
    """Convert '45.954 µs' or '1.2345 ms' to milliseconds."""
    time_str = time_str.strip()
    if "µs" in time_str or "us" in time_str:
        return float(time_str.replace("µs", "").replace("us", "").strip()) / 1000.0
    elif "ms" in time_str:
        return float(time_str.replace("ms", "").strip())
    elif "s" in time_str:
        return float(time_str.replace("s", "").strip()) * 1000.0
    return float(time_str)


def parse_bench4_log(log_path: str) -> list:
    """
    Parse bench4 log and return list of entries sorted by specificity.
    Each entry: {prefix, specificity, time_ms, std_ms, min_ms, max_ms, thrpt}
    """
    bench_pattern = re.compile(
        r"^bench4_regex_seq_\w+_Maximiliano/regex_seq/(.+)$"
    )
    entries = []

    with open(log_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        match = bench_pattern.match(line)
        if match:
            prefix = match.group(1)
            time_vals = []
            thrpt_val = None

            for j in range(i + 1, min(i + 10, len(lines))):
                next_line = lines[j].strip()

                time_match = re.search(r"time:\s*\[([^\]]+)\]", next_line)
                if time_match:
                    parts = time_match.group(1).split()
                    # Extract all three time values: [min, median, max]
                    for k in range(0, len(parts) - 1, 2):
                        try:
                            time_vals.append(parse_time_value(parts[k] + " " + parts[k + 1]))
                        except (ValueError, IndexError):
                            pass

                thrpt_match = re.search(r"thrpt:\s*\[([^\]]+)\]", next_line)
                if thrpt_match:
                    thrpt_parts = thrpt_match.group(1).split()
                    if len(thrpt_parts) >= 5:
                        thrpt_val = float(thrpt_parts[2].replace("Melem/s", "").strip())
                    elif len(thrpt_parts) >= 2:
                        thrpt_val = float(thrpt_parts[0].replace("Melem/s", "").strip())

                if time_vals and thrpt_val is not None:
                    break

            if len(time_vals) >= 3 and thrpt_val is not None:
                time_min = time_vals[0]
                time_median = time_vals[1]
                time_max = time_vals[2]
                # Estimate std from quartile range (IQR ≈ 1.35σ for normal)
                est_std = (time_max - time_min) / (2 * 1.35)

                full_len = NAME_LEN["Maximiliano"]
                specificity = (len(prefix) / full_len) * 100.0

                entries.append({
                    "prefix": prefix,
                    "specificity": round(specificity, 1),
                    "time_ms": time_median,
                    "std_ms": est_std,
                    "min_ms": time_min,
                    "max_ms": time_max,
                    "thrpt": thrpt_val * 1e6,  # convert Melem/s to elem/s
                })

        i += 1

    entries.sort(key=lambda e: e["specificity"])
    return entries


# ── Graph generation ───────────────────────────────────────────────────────────
def generate_individual_graph(entries: list, title: str, filepath: str):
    """Generate a single graph2 plot: solid blue line, round markers, green match bars, cyan band."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    specificities = np.array([e["specificity"] for e in entries])
    times = np.array([e["time_ms"] for e in entries])
    stds = np.array([e["std_ms"] for e in entries])
    mins = np.array([e["min_ms"] for e in entries])
    maxs = np.array([e["max_ms"] for e in entries])
    matches = np.array([e.get("matches", 0) for e in entries])
    has_matches = any(m > 0 for m in matches)

    fig, ax1 = plt.subplots(figsize=(10, 6))

    # ── Shaded min-max range (light cyan) ──
    ax1.fill_between(
        specificities, mins, maxs,
        alpha=0.3, color=SHADE_COLOR, zorder=1,
        label="Rango min-max",
    )

    # ── Mean line: solid blue with round markers ──
    ax1.plot(
        specificities, times,
        color=BLUE, linestyle="-", marker="o",
        linewidth=2, markersize=6, zorder=3,
    )

    # ── Error bars (σ) — same solid blue ──
    for s, t, std in zip(specificities, times, stds):
        ax1.vlines(s, t - std, t + std, colors=BLUE, linewidth=2, zorder=2)
        cap_w = 0.3
        ax1.hlines(t - std, s - cap_w, s + cap_w, colors=BLUE, linewidth=2, zorder=2)
        ax1.hlines(t + std, s - cap_w, s + cap_w, colors=BLUE, linewidth=2, zorder=2)

    ax1.set_xlabel("Especificidad (%)", fontsize=11)
    ax1.set_ylabel("Tiempo medio (ms)", fontsize=11)
    ax1.set_xlim(0, 105)
    ax1.grid(True, alpha=0.3)

    # ── Right Y-axis: matches (pastel green bars) ──
    legend_handles = [
        Line2D([0], [0], color=BLUE, linewidth=2, label="Media ± σ"),
        Line2D([0], [0], color=SHADE_COLOR, linewidth=8, alpha=0.5, label="Rango min-max"),
    ]

    if has_matches:
        ax2 = ax1.twinx()
        ax2.bar(
            specificities, matches,
            width=5, alpha=0.65, color=MATCH_COLOR, edgecolor="none",
            label="Matches", zorder=0,
        )
        ax2.set_ylabel("Matches", fontsize=11, color="#2e7d32")
        ax2.tick_params(axis="y", labelcolor="#2e7d32")
        legend_handles.append(
            Line2D([0], [0], color=MATCH_COLOR, linewidth=8, alpha=0.65, label="Matches"),
        )

    ax1.legend(handles=legend_handles, loc="best", fontsize=9)

    ax1.set_title(title, fontsize=12)
    plt.tight_layout()
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)


def generate_composite(all_plots: list, filepath: str):
    """Generate the composite grid of all bench5 individual plots."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # all_plots: list of (title_text, entries)
    n = len(all_plots)
    cols = 3
    rows = math.ceil(n / cols)

    fig, axes = plt.subplots(rows, cols, figsize=(18, rows * 5))
    axes_flat = axes.flatten() if n > 1 else [axes]

    for idx, (title_text, entries) in enumerate(all_plots):
        ax1 = axes_flat[idx]

        specificities = np.array([e["specificity"] for e in entries])
        times = np.array([e["time_ms"] for e in entries])
        stds = np.array([e["std_ms"] for e in entries])
        mins_arr = np.array([e["min_ms"] for e in entries])
        maxs_arr = np.array([e["max_ms"] for e in entries])
        matches = np.array([e.get("matches", 0) for e in entries])
        thrpts = np.array([e["thrpt"] for e in entries])
        has_matches = any(m > 0 for m in matches)

        # Throughput normalization
        thrpt_min = thrpts.min()
        thrpt_max = thrpts.max()
        norm = Normalize(vmin=thrpt_min, vmax=thrpt_max)

        # Shaded range (cyan)
        ax1.fill_between(specificities, mins_arr, maxs_arr,
                         alpha=0.3, color=SHADE_COLOR, zorder=1)

        # Mean line colored by throughput
        if len(specificities) >= 2:
            points = np.column_stack([specificities, times]).reshape(-1, 1, 2)
            segments = np.concatenate([points[:-1], points[1:]], axis=1)
            seg_thrpts = (thrpts[:-1] + thrpts[1:]) / 2.0

            lc = LineCollection(
                segments, cmap=THROUGHPUT_CMAP, norm=norm,
                linewidth=1.5, zorder=3,
            )
            lc.set_array(seg_thrpts)
            ax1.add_collection(lc)

        # Markers
        ax1.scatter(
            specificities, times, c=thrpts, cmap=THROUGHPUT_CMAP, norm=norm,
            s=20, zorder=4, edgecolors="white", linewidths=0.3, marker="o",
        )

        # Error bars colored by throughput
        for s, t, std, thr in zip(specificities, times, stds, thrpts):
            color = THROUGHPUT_CMAP(norm(thr))
            ax1.vlines(s, t - std, t + std, colors=color, linewidth=1.5, zorder=2)
            cap_w = 0.3
            ax1.hlines(t - std, s - cap_w, s + cap_w, colors=color, linewidth=1.5, zorder=2)
            ax1.hlines(t + std, s - cap_w, s + cap_w, colors=color, linewidth=1.5, zorder=2)

        # Throughput annotations
        for s, t, thr in zip(specificities, times, thrpts):
            if thr >= 1e6:
                label = f"{thr / 1e6:.0f}M/s"
            elif thr >= 1e3:
                label = f"{thr / 1e3:.0f}K/s"
            else:
                label = f"{thr:.0f}/s"
            ax1.annotate(label, (s, t),
                         textcoords="offset points", xytext=(0, 8),
                         fontsize=6, color=BLACK, ha="center")

        # Matches bars (pastel green)
        if has_matches:
            ax2 = ax1.twinx()
            ax2.bar(specificities, matches, width=5, alpha=0.65,
                    color=MATCH_COLOR, edgecolor="none", zorder=0)
            ax2.set_ylabel("Matches", fontsize=8, color=BLACK)
            ax2.tick_params(axis="y", labelcolor=BLACK, labelsize=7)

        ax1.set_xlabel("Especificidad (%)", fontsize=8, color=BLACK)
        ax1.set_ylabel("Tiempo (ms)", fontsize=8, color=BLACK)
        ax1.tick_params(axis="x", colors=BLACK)
        ax1.tick_params(axis="y", colors=BLACK)
        ax1.set_xlim(0, 105)
        ax1.grid(True, alpha=0.3)
        ax1.set_title(title_text, fontsize=9, color=BLACK)

    # Hide unused subplots
    for idx in range(n, len(axes_flat)):
        axes_flat[idx].set_visible(False)

    plt.tight_layout()
    fig.savefig(filepath, dpi=150, bbox_inches="tight")
    plt.close(fig)


# ── Main ───────────────────────────────────────────────────────────────────────
def main():
    import matplotlib
    matplotlib.use("Agg")

    os.makedirs(GRAPHS_DIR, exist_ok=True)
    generated = []

    # ════════════════════════════════════════════════════════════════════════════
    # 1. Parse bench5 CSV
    # ════════════════════════════════════════════════════════════════════════════
    print("Parsing bench5 CSV...")
    bench5_data = parse_bench5_csv(BENCH5_CSV)

    composite_plots = []  # for the grid image

    for dataset in DATASETS:
        if dataset not in bench5_data:
            print(f"  WARNING: no bench5 data for '{dataset}'")
            continue

        for name in NAMES:
            if name not in bench5_data[dataset]:
                print(f"  WARNING: no bench5 data for {name}/{dataset}")
                continue

            entries = bench5_data[dataset][name]
            title = f"bench5 — {dataset} — {name}"
            fname = f"graph3_bench5_{dataset}_{name}.png"
            fpath = os.path.join(GRAPHS_DIR, fname)

            generate_individual_graph(entries, title, fpath)
            generated.append(fpath)
            print(f"  Generated: {fname}")

            composite_plots.append((title, entries))

    # ════════════════════════════════════════════════════════════════════════════
    # 2. Parse bench4 logs
    # ════════════════════════════════════════════════════════════════════════════
    print("\nParsing bench4 logs...")
    for label, log_path in BENCH4_LOGS.items():
        if not os.path.exists(log_path):
            print(f"  WARNING: log not found: {log_path}")
            continue

        entries = parse_bench4_log(log_path)
        if not entries:
            print(f"  WARNING: no entries parsed from {log_path}")
            continue

        title = f"bench4 — {label} — Maximiliano"
        fname = f"graph3_bench4_{label}_Maximiliano.png"
        fpath = os.path.join(GRAPHS_DIR, fname)

        generate_individual_graph(entries, title, fpath)
        generated.append(fpath)
        print(f"  Generated: {fname}")

    # ════════════════════════════════════════════════════════════════════════════
    # 3. Composite grid (bench5 only — 15 plots)
    # ════════════════════════════════════════════════════════════════════════════
    if composite_plots:
        composite_path = os.path.join(GRAPHS_DIR, "graph3_especificidad_completa.png")
        print(f"\nGenerating composite: graph3_especificidad_completa.png")
        generate_composite(composite_plots, composite_path)
        generated.append(composite_path)

    # ── Summary ──
    print(f"\n{'='*50}")
    print(f"Total graph3 images generated: {len(generated)}")
    print(f"Output directory: {GRAPHS_DIR}")
    print(f"{'='*50}")
    return 0


if __name__ == "__main__":
    exit(main())
