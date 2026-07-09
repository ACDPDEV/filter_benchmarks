#!/usr/bin/env bash
# run_bench7.sh — Run bench7 (regex seq on 5 datasets) and generate graphs.
#
# Usage:
#   ./scripts/run_bench7.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FINAL="$ROOT/final"
GRAPHS="$ROOT/graphs"
LOG_FILE="$ROOT/bench7_log.txt"

mkdir -p "$FINAL" "$GRAPHS"

echo "========================================" | tee "$LOG_FILE"
echo " Bench7 — Regex Seq × 5 datasets"       | tee -a "$LOG_FILE"
echo " $(date)"                                 | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"

# --- Step 1: Compile and run bench7 ---
echo ""                                        | tee -a "$LOG_FILE"
echo ">>> Compiling bench7_regex_seq_full..."  | tee -a "$LOG_FILE"
cargo bench --bench bench7_regex_seq_full \
    --manifest-path "$ROOT/Cargo.toml" \
    2>&1 | tee -a "$LOG_FILE"

echo ""                                        | tee -a "$LOG_FILE"
echo ">>> Benchmark completed."                | tee -a "$LOG_FILE"

# --- Step 2: Generate graphs ---
echo ""                                        | tee -a "$LOG_FILE"
echo ">>> Generating graphs..."                | tee -a "$LOG_FILE"
python3 "$ROOT/scripts/generate_bench7_graphs.py" 2>&1 | tee -a "$LOG_FILE"

# --- Step 3: Copy results to final/ ---
echo ""                                        | tee -a "$LOG_FILE"
echo ">>> Copying results to final/..."        | tee -a "$LOG_FILE"

if [ -f "$ROOT/bench7_output_set_size.csv" ]; then
    cp "$ROOT/bench7_output_set_size.csv" "$FINAL/"
    echo "  CSV  -> final/bench7_output_set_size.csv"  | tee -a "$LOG_FILE"
fi

if [ -d "$GRAPHS" ] && ls "$GRAPHS"/bench7_*.png 1>/dev/null 2>&1; then
    cp "$GRAPHS"/bench7_*.png "$FINAL/" 2>/dev/null || true
    echo "  Graphs -> final/bench7_*.png"               | tee -a "$LOG_FILE"
fi

# --- Step 4: Summary ---
echo ""                                        | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"
echo " Done!"                                  | tee -a "$LOG_FILE"
echo "========================================" | tee -a "$LOG_FILE"
echo " Log:     $LOG_FILE"                     | tee -a "$LOG_FILE"
echo " CSV:     $ROOT/bench7_output_set_size.csv" | tee -a "$LOG_FILE"
echo " Graphs:  $GRAPHS/bench7_*.png"          | tee -a "$LOG_FILE"
echo " Final:   $FINAL/"                       | tee -a "$LOG_FILE"

if [ -f "$ROOT/bench7_output_set_size.csv" ]; then
    ROWS=$(wc -l < "$ROOT/bench7_output_set_size.csv")
    echo ""                                    | tee -a "$LOG_FILE"
    echo "CSV rows (including header): $ROWS"  | tee -a "$LOG_FILE"
fi

ls "$GRAPHS"/bench7_*.png 2>/dev/null | wc -l | xargs -I{} echo "Graphs generated: {}" | tee -a "$LOG_FILE"
