#!/usr/bin/env bash
# run_all.sh — Genera datasets, corre benchmarks y genera gráficas.
# Uso:
#   ./scripts/run_all.sh --fast   10 samples, solo pequeño (~2 min)
#   ./scripts/run_all.sh --full   100 samples, solo pequeño (~25 min)
#   ./scripts/run_all.sh          100 samples, todos los datasets (~75 min)

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FINAL="$ROOT/final"
DATA="$ROOT/data"
BENCH_DIR="$ROOT/benches"

MODE="${1:-full}"
mkdir -p "$FINAL" "$DATA"

# --- Helper: toggle sample_size en bench files ---
disable_sample_limit() {
    for f in "$BENCH_DIR"/*.rs; do
        sed -i 's/^            group\.sample_size(10);/            \/\/ group.sample_size(10);/' "$f"
        sed -i 's/^        group\.sample_size(10);/        \/\/ group.sample_size(10);/' "$f"
    done
    echo "sample_size(10) deshabilitado — usando 100 samples"
}

restore_sample_limit() {
    for f in "$BENCH_DIR"/*.rs; do
        sed -i 's|^            // group\.sample_size(10);|            group.sample_size(10);|' "$f"
        sed -i 's|^        // group\.sample_size(10);|        group.sample_size(10);|' "$f"
    done
}

# Trap para restaurar si se corta con Ctrl+C
trap restore_sample_limit EXIT

echo "========================================"
echo " 1/4 Generando datasets CSV"
echo "========================================"
if ls "$DATA"/dataset_*.csv 1>/dev/null 2>&1; then
    echo "Datasets ya existen, saltando generación."
else
    cargo run --release --bin generate_data --manifest-path "$ROOT/Cargo.toml"
fi

case "$MODE" in
    --fast)
        echo ""
        echo "========================================"
        echo " 2/4 Benchmark 2 — pequeño, 10 samples (~2 min)"
        echo "========================================"
        cargo bench --bench bench2_multiple_algorithms \
            --manifest-path "$ROOT/Cargo.toml" \
            -- "pequeño" \
            2>&1 | tee "$FINAL/bench2_pequeno_fast.txt"
        ;;
    --full)
        echo ""
        echo "========================================"
        echo " 2/4 Benchmark 2 — pequeño, 100 samples (~25 min)"
        echo "========================================"
        disable_sample_limit
        cargo bench --bench bench2_multiple_algorithms \
            --manifest-path "$ROOT/Cargo.toml" \
            -- "pequeño" \
            2>&1 | tee "$FINAL/bench2_pequeno_full.txt"
        ;;
    *)
        echo ""
        echo "========================================"
        echo " 2/4 Benchmark 1 — regex × 3 datasets"
        echo "========================================"
        disable_sample_limit
        cargo bench --bench bench1_single_algorithm \
            --manifest-path "$ROOT/Cargo.toml" \
            2>&1 | tee "$FINAL/bench1_all.txt"

        echo ""
        echo "========================================"
        echo " 3/4 Benchmark 2 — 3 algoritmos × 3 datasets"
        echo "========================================"
        cargo bench --bench bench2_multiple_algorithms \
            --manifest-path "$ROOT/Cargo.toml" \
            2>&1 | tee "$FINAL/bench2_all.txt"
        ;;
esac

restore_sample_limit

echo ""
echo "========================================"
echo " Generando gráficas"
echo "========================================"
python3 "$ROOT/scripts/generate_graphs.py"

echo ""
echo "========================================"
echo " ¡Listo!"
echo "========================================"
echo " Resultados en: $FINAL/"
echo " Gráficas en:   $FINAL/graphs/"
echo " JSON en:       $FINAL/data/"
