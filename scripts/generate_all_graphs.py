#!/usr/bin/env python3
"""
Unified graph generator for bench4 and bench5 filter benchmarks.
Generates 3 graph types from CSV output files.

Graph 1: Specificity vs Time (simple line plot)
Graph 2: Specificity + Matches vs Time (dual axis)
Graph 3: Specificity Complete (throughput gradient, error bars, min-max band)
"""

import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.cm as cm
import numpy as np


def compute_specificity(prefix: str, name: str) -> float:
    """Compute specificity as (len(prefix) / len(name)) * 100."""
    if len(name) == 0:
        return 0.0
    return (len(prefix) / len(name)) * 100.0


def make_xtick_labels(df: pd.DataFrame) -> list[str]:
    """Build formatted X-axis labels like 'M (9%)', 'Ma (18%)', etc."""
    return [f"{row['prefijo']} ({row['specificity']:.0f}%)" for _, row in df.iterrows()]


def graph1(df: pd.DataFrame, bench: str, dataset: str, nombre: str, output_dir: str, labels: list[str]):
    """Especificidad vs Tiempo — solid blue line with round markers."""
    fig, ax = plt.subplots(figsize=(14, 6))

    y = df['time_mean_ms'].values
    positions = np.arange(len(y))

    ax.plot(positions, y, color='#1565c0', linewidth=2, marker='o', markersize=6, zorder=3)

    ax.set_xlabel('Prefijo (Especificidad %)', fontsize=12, color='#000000')
    ax.set_ylabel('Tiempo (ms)', fontsize=12, color='#000000')
    ax.set_title(f'Especificidad vs Tiempo — {bench} / {dataset} / {nombre}', fontsize=14, color='#000000')
    ax.tick_params(colors='#000000')
    ax.set_facecolor('white')
    fig.patch.set_facecolor('white')

    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=30, ha='right', fontsize=9)

    for spine in ax.spines.values():
        spine.set_edgecolor('#000000')

    plt.tight_layout()
    fname = f'graph1_{bench}_{dataset}_{nombre}.png'
    fpath = os.path.join(output_dir, fname)
    fig.savefig(fpath, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f'  ✓ {fname}')
    return fpath


def graph2(df: pd.DataFrame, bench: str, dataset: str, nombre: str, output_dir: str, labels: list[str]):
    """Especificidad + Matches vs Tiempo — dual axis (time line + matches bars)."""
    fig, ax1 = plt.subplots(figsize=(14, 6))

    x = df['specificity'].values
    y_time = df['time_mean_ms'].values
    y_matches = df['matches'].values

    # Use integer positions for X axis
    positions = np.arange(len(x))

    # Left axis: time
    ax1.plot(positions, y_time, color='#1565c0', linewidth=2, marker='o', markersize=6, zorder=3, label='Tiempo')
    ax1.set_xlabel('Prefijo (Especificidad %)', fontsize=12, color='#000000')
    ax1.set_ylabel('Tiempo (ms)', fontsize=12, color='#1565c0')
    ax1.tick_params(axis='y', colors='#1565c0')
    ax1.tick_params(axis='x', colors='#000000')
    ax1.set_xticks(positions)
    ax1.set_xticklabels(labels, rotation=30, ha='right', fontsize=9)

    # Right axis: matches
    ax2 = ax1.twinx()
    bar_width = 0.6
    ax2.bar(positions, y_matches, width=bar_width, color='#a5d6a7', alpha=0.7, zorder=1, label='Matches')
    ax2.set_ylabel('Matches', fontsize=12, color='#2e7d32')
    ax2.tick_params(axis='y', colors='#2e7d32')

    ax1.set_title(f'Especificidad + Matches vs Tiempo — {bench} / {dataset} / {nombre}',
                  fontsize=14, color='#000000')

    ax1.set_facecolor('white')
    fig.patch.set_facecolor('white')
    for spine in ax1.spines.values():
        spine.set_edgecolor('#000000')
    for spine in ax2.spines.values():
        spine.set_edgecolor('#000000')

    plt.tight_layout()
    fname = f'graph2_{bench}_{dataset}_{nombre}.png'
    fpath = os.path.join(output_dir, fname)
    fig.savefig(fpath, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f'  ✓ {fname}')
    return fpath


def graph3(df: pd.DataFrame, bench: str, dataset: str, nombre: str, output_dir: str, labels: list[str]):
    """Especificidad Completa — throughput gradient line, std dev bars, min-max band, match bars, colorbar."""
    fig, ax1 = plt.subplots(figsize=(16, 8))

    x = df['specificity'].values
    y_time = df['time_mean_ms'].values
    y_std = df['time_std_dev_ms'].values
    y_min = df['time_min_ms'].values
    y_max = df['time_max_ms'].values
    y_matches = df['matches'].values
    throughput = df['throughput_elems_per_sec'].values

    # Use integer positions for X axis
    positions = np.arange(len(x))

    # Throughput colormap: dark blue → red → yellow
    cmap = LinearSegmentedColormap.from_list('throughput',
        [(0.0, '#1a237e'), (0.5, '#c62828'), (1.0, '#f9a825')])

    # Normalize throughput to [0, 1]
    t_min, t_max = throughput.min(), throughput.max()
    if t_max > t_min:
        t_norm = (throughput - t_min) / (t_max - t_min)
    else:
        t_norm = np.zeros_like(throughput, dtype=float)

    colors = cmap(t_norm)

    # --- Min-max shaded band (light cyan) ---
    ax1.fill_between(positions, y_min, y_max, color='#b3e5fc', alpha=0.3, zorder=1, label='Min-Max')

    # --- Throughput-colored line using LineCollection ---
    points = np.array([positions, y_time]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    lc = LineCollection(segments, colors=cmap(t_norm[:-1]), linewidths=2.5, zorder=3)
    ax1.add_collection(lc)

    # --- Markers colored by throughput ---
    for i in range(len(x)):
        ax1.scatter(positions[i], y_time[i], color=colors[i], s=40, zorder=5, edgecolors='black', linewidths=0.3)

    # --- Std dev error bars colored by throughput ---
    for i in range(len(x)):
        ax1.errorbar(positions[i], y_time[i], yerr=y_std[i], fmt='none', ecolor=colors[i],
                     elinewidth=1.5, capsize=3, capthick=1.5, zorder=4)

    # Fix axes limits after line collection
    ax1.set_xlim(-0.5, len(x) - 0.5)
    ax1.set_ylim(y_min.min() * 0.95, y_max.max() * 1.05)

    ax1.set_xlabel('Prefijo (Especificidad %)', fontsize=12, color='#000000')
    ax1.set_ylabel('Tiempo (ms)', fontsize=12, color='#000000')
    ax1.tick_params(colors='#000000')
    ax1.set_xticks(positions)
    ax1.set_xticklabels(labels, rotation=30, ha='right', fontsize=9)

    # --- Match bars on twin axis colored by throughput ---
    ax2 = ax1.twinx()
    bar_width = 0.6
    bars = ax2.bar(positions, y_matches, width=bar_width, color=colors, alpha=0.75, zorder=2, edgecolor='black', linewidth=0.3)
    ax2.set_ylabel('Matches', fontsize=12, color='#000000')
    ax2.tick_params(axis='y', colors='#000000')

    # --- Colorbar for throughput ---
    sm = cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(vmin=t_min, vmax=t_max))
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax1, pad=0.12, aspect=30)
    cbar.set_label('Throughput (elems/s)', fontsize=11, color='#000000')
    cbar.ax.tick_params(colors='#000000')

    ax1.set_title(f'Especificidad Completa — {bench} / {dataset} / {nombre}',
                  fontsize=14, color='#000000')

    ax1.set_facecolor('white')
    fig.patch.set_facecolor('white')
    for spine in ax1.spines.values():
        spine.set_edgecolor('#000000')
    for spine in ax2.spines.values():
        spine.set_edgecolor('#000000')

    plt.tight_layout()
    fname = f'graph3_{bench}_{dataset}_{nombre}.png'
    fpath = os.path.join(output_dir, fname)
    fig.savefig(fpath, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f'  ✓ {fname}')
    return fpath


def process_bench(csv_path: str, bench: str, output_dir: str):
    """Process a benchmark CSV and generate all 3 graphs per dataset/nombre group."""
    df = pd.read_csv(csv_path)
    print(f'\nProcessing {bench} ({csv_path})')

    # Compute derived columns
    df['specificity'] = df.apply(lambda r: compute_specificity(r['prefijo'], r['nombre']), axis=1)
    df['time_mean_ms'] = df['time_mean_ns'] / 1_000_000
    df['time_std_dev_ms'] = df['time_std_dev_ns'] / 1_000_000
    df['time_min_ms'] = df['time_min_ns'] / 1_000_000
    df['time_max_ms'] = df['time_max_ns'] / 1_000_000

    generated = []

    for (dataset, nombre), group in df.groupby(['dataset', 'nombre']):
        # Sort by specificity so line plots read left to right
        g = group.sort_values('specificity').reset_index(drop=True)

        # Build formatted X-axis labels
        labels = make_xtick_labels(g)

        print(f'  {bench}/{dataset}/{nombre} ({len(g)} rows)')

        f1 = graph1(g, bench, dataset, nombre, output_dir, labels)
        f2 = graph2(g, bench, dataset, nombre, output_dir, labels)
        f3 = graph3(g, bench, dataset, nombre, output_dir, labels)
        generated.extend([f1, f2, f3])

    return generated


def main():
    base_dir = '/home/acdp/Documentos/UNT/C1/DPLM/PROC1/filter_benchmarks'
    output_dir = os.path.join(base_dir, 'graphs')
    os.makedirs(output_dir, exist_ok=True)

    benchmarks = [
        (os.path.join(base_dir, 'bench4_output_set_size.csv'), 'bench4'),
        (os.path.join(base_dir, 'bench5_output_set_size.csv'), 'bench5'),
    ]

    all_generated = []
    for csv_path, bench in benchmarks:
        all_generated.extend(process_bench(csv_path, bench, output_dir))

    print(f'\n{"="*60}')
    print(f'Total files generated: {len(all_generated)}')
    print(f'Output directory: {output_dir}')
    print(f'\nAll generated files:')
    for f in sorted(all_generated):
        print(f'  {f}')


if __name__ == '__main__':
    main()
