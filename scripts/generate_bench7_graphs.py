#!/usr/bin/env python3
"""
Script para generar gráficas de rendimiento a partir de la salida CSV de bench7.

Lee bench7_output_set_size.csv y genera 3 gráficas por dataset
(3 x 5 = 15 gráficas en total):

  Gráfica 1: Línea simple
    Eje X: prefijo + especificidad %
    Eje Y: time_mean_ns

  Gráfica 2: Línea + eje dual
    Eje Y primario: time_mean_ns (línea)
    Eje Y secundario: matches (gráfico de barras)

  Gráfica 3: Igual a gráfica 2 + barras de varianza + etiqueta de throughput + banda min/max
    Eje Y primario: time_mean_ns (línea) + time_std_dev_ns (barras de error)
    Eje Y secundario: matches (gráfico de barras)
    Anotaciones: etiqueta de throughput "X.XX Melems/s", banda sombreada min/max

Todas las gráficas se guardan en el directorio graphs/.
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
    Gráfica 1: Línea simple — X: prefijo (especificidad %), Y: time_mean_ns.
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
        label="Regex Secuencial",
    )

    # Anotar nombres de prefijo en cada punto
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

    ax.set_xlabel("Especificidad del Prefijo (%)", fontsize=12)
    ax.set_ylabel("Tiempo (ms)", fontsize=12)
    ax.set_title(
        f"Maximiliano - Dataset {ds_label} - Regex Secuencial",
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
    Gráfica 2: Eje dual — eje Y primario: time_mean_ns (línea), eje Y secundario: matches (barras).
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

    # Gráfico de barras para coincidencias (eje Y secundario)
    ax2 = ax1.twinx()
    bar_width = 0.4
    bars = ax2.bar(
        x - bar_width / 2, matches, bar_width,
        color=LIGHT_BLUE, alpha=0.6, label="Coincidencias", zorder=1,
    )
    ax2.set_ylabel("Cantidad de Coincidencias", fontsize=12, color=GRAY)
    ax2.tick_params(axis="y", labelcolor=GRAY)

    # Línea para tiempo (eje Y primario)
    ax1.plot(
        x, times_ms,
        color=BLUE, linestyle="-", marker="o",
        linewidth=2, markersize=6, zorder=3,
        label="Regex Secuencial",
    )
    ax1.set_xlabel("Prefijo (Especificidad %)", fontsize=12)
    ax1.set_ylabel("Tiempo (ms)", fontsize=12, color=BLUE)
    ax1.tick_params(axis="y", labelcolor=BLUE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(
        [f"{r['prefix']}\n{r['specificity']:.0f}%" for r in rows],
        fontsize=8,
    )

    # Leyenda combinada
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="best", fontsize=10)

    ax1.set_title(
        f"Maximiliano - Dataset {ds_label} - Regex Secuencial",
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
    Gráfica 3: Eje dual + barras de varianza + etiqueta de throughput + banda min/max.
    Eje Y primario: time_mean_ns con barras de error de std_dev y banda sombreada min/max.
    Eje Y secundario: matches (barras).
    Anotaciones: etiqueta de throughput por punto.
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

    # Gráfico de barras para coincidencias (eje Y secundario)
    ax2 = ax1.twinx()
    bar_width = 0.4
    ax2.bar(
        x - bar_width / 2, matches, bar_width,
        color=LIGHT_BLUE, alpha=0.5, label="Coincidencias", zorder=1,
    )
    ax2.set_ylabel("Cantidad de Coincidencias", fontsize=12, color=GRAY)
    ax2.tick_params(axis="y", labelcolor=GRAY)

    # Banda sombreada min/max (eje Y primario)
    ax1.fill_between(
        x, mins_ms, maxs_ms,
        alpha=0.1, color=BLUE, zorder=1,
        label="Banda Mín-Máx",
    )

    # Línea con barras de error (eje Y primario)
    ax1.errorbar(
        x, times_ms, yerr=std_devs_ms,
        color=BLUE, linestyle="-", marker="o",
        linewidth=2, markersize=6, capsize=3, capthick=1.5,
        ecolor=RED, elinewidth=1.5,
        zorder=3,
        label="Regex Secuencial (media +/- desv)",
    )

    # Etiquetas de throughput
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

    ax1.set_xlabel("Prefijo (Especificidad %)", fontsize=12)
    ax1.set_ylabel("Tiempo (ms)", fontsize=12, color=BLUE)
    ax1.tick_params(axis="y", labelcolor=BLUE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(
        [f"{r['prefix']}\n{r['specificity']:.0f}%" for r in rows],
        fontsize=8,
    )

    # Leyenda combinada
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="best", fontsize=9)

    ax1.set_title(
        f"Maximiliano - Dataset {ds_label} - Regex Secuencial (Varianza + Throughput)",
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
    print("Generador de Gráficas Bench7")
    print("=" * 60)

    if not os.path.exists(CSV_FILE):
        print(f"ERROR: Archivo CSV no encontrado: {CSV_FILE}")
        print("Ejecute bench7 primero: cargo bench --bench bench7_regex_seq_full")
        return 1

    data = load_csv(CSV_FILE)
    os.makedirs(GRAPHS_DIR, exist_ok=True)

    total_graphs = 0

    for ds_label in DATASETS:
        if ds_label not in data:
            print(f"ADVERTENCIA: No hay datos para el dataset '{ds_label}', omitiendo.")
            continue

        rows = data[ds_label]
        print(f"\nProcesando dataset: {ds_label} ({len(rows)} prefijos)")

        # Gráfica 1
        path1 = generate_graph1(ds_label, rows, GRAPHS_DIR)
        print(f"  Generada: {os.path.basename(path1)}")
        total_graphs += 1

        # Gráfica 2
        path2 = generate_graph2(ds_label, rows, GRAPHS_DIR)
        print(f"  Generada: {os.path.basename(path2)}")
        total_graphs += 1

        # Gráfica 3
        path3 = generate_graph3(ds_label, rows, GRAPHS_DIR)
        print(f"  Generada: {os.path.basename(path3)}")
        total_graphs += 1

    print(f"\n{'=' * 60}")
    print(f"Resumen")
    print(f"{'=' * 60}")
    print(f"Total de gráficas generadas: {total_graphs}")
    print(f"Directorio de salida: {GRAPHS_DIR}/")

    return 0


if __name__ == "__main__":
    exit(main())
