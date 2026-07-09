# Benchmark 7 — Regex Sequential × 5 Datasets

## Overview

Bench7 measures the performance of the **sequential regex matching** algorithm (`regex_seq`) for the name **"Maximiliano"** across **5 datasets** of increasing size (1K to 10M records).

It is part of the `filter_benchmarks` project — a Rust + Criterion benchmarking suite that compares name-filtering algorithms under progressive prefix queries.

**Key characteristics:**
- Single algorithm: case-insensitive regex anchored to the start of the string
- Single target name: Maximiliano (11 characters, 11 progressive prefixes)
- Sequential iteration only (no Rayon parallelism)
- 3 graph types per dataset × 5 datasets = **15 total graphs**

---

## Algorithm: `regex_seq`

The algorithm is implemented in `src/lib.rs` as the `contar_regex` function:

```rust
pub fn contar_regex(nombres: &[String], prefijo: &str) -> usize {
    let patron = format!("(?i)^{}", regex::escape(prefijo));
    let re = regex::Regex::new(&patron).unwrap();
    nombres.iter().filter(|n| re.is_match(n)).count()
}
```

### How it works

1. **Pattern construction**: For each prefix, builds a regex pattern `(?i)^{prefix}`
   - `(?i)` — case-insensitive flag
   - `^` — anchor to start of string (only matches names that *begin* with the prefix)
   - `{prefix}` — the progressive prefix, escaped via `regex::escape` for safety
2. **Sequential scan**: Iterates through every name in the `Vec<String>` using `.iter()` (no Rayon, no parallelism)
3. **Match test**: `re.is_match(n)` evaluates the regex against each name
4. **Count**: Filters and counts all matches

### Why regex?

- **Flexible pattern matching**: regex supports complex patterns beyond simple prefix matching (Unicode classes, lookaheads, groups)
- **Unicode support**: the `regex` crate handles Unicode natively, so names with accents (é, ñ, ü) work correctly
- **Anchoring**: the `^` anchor ensures only names *starting with* the prefix match (not names merely *containing* it)
- **Case insensitivity**: the `(?i)` flag handles "M", "m", "MAXIMILIANO", "maximiliano" uniformly

### Why sequential?

Bench7 specifically isolates the sequential baseline to compare against parallel variants (bench4/bench6 use Rayon). The sequential version establishes the single-threaded cost per dataset size.

---

## Benchmark Configuration

| Parameter | Value | Purpose |
|-----------|-------|---------|
| Framework | Criterion 0.5 | Statistical benchmarking with HTML reports |
| `sample_size` | 10 iterations | Sufficient for timing stability on large datasets |
| Warmup | 3 iterations | Ensures CPU caches and JIT are warmed |
| Manual timing | 10 samples per prefix | Captures mean, std dev, median, min, max for CSV |
| Throughput | `Throughput::Elements(N)` | Reports elements/second alongside timing |

The benchmark uses **two measurement paths** simultaneously:
1. **Criterion's internal measurement** — used for its statistical analysis and HTML reports
2. **Manual `Instant::now()` timing** — writes raw metrics to the CSV file for custom graph generation

---

## Datasets

| Label | File | Records | Description |
|-------|------|---------|-------------|
| `1k` | `data/dataset_pequeño.csv` | ~1,000 | Small dataset for baseline |
| `50k` | `data/dataset_mediano.csv` | ~50,000 | Medium dataset |
| `500k` | `data/dataset_grande.csv` | ~500,000 | Large dataset |
| `1m` | `data/dataset_1m.csv` | ~1,000,000 | 1 million records |
| `10m` | `data/dataset_10m.csv` | ~10,000,000 | 10 million records |

### CSV schema

Each dataset has three columns:

```csv
nombre,edad,ciudad
Maximiliano,34,Lima
Renzo,28,Bogotá
...
```

- `nombre` — the name being filtered (the benchmark target)
- `edad` — random age (not used in filtering)
- `ciudad` — random city (not used in filtering)

The name "Maximiliano" always appears at least once in each dataset. The remaining names are randomly generated.

---

## Prefix Progression

The name **Maximiliano** has 11 characters, producing 11 progressive prefixes:

| # | Prefix | Length | Specificity | Matches (1k) |
|---|--------|--------|-------------|--------------|
| 1 | `M` | 1 | 9.1% | 62 |
| 2 | `Ma` | 2 | 18.2% | 53 |
| 3 | `Max` | 3 | 27.3% | 1 |
| 4 | `Maxi` | 4 | 36.4% | 1 |
| 5 | `Maxim` | 5 | 45.5% | 1 |
| 6 | `Maximi` | 6 | 54.5% | 1 |
| 7 | `Maximil` | 7 | 63.6% | 1 |
| 8 | `Maximili` | 8 | 72.7% | 1 |
| 9 | `Maximilia` | 9 | 81.8% | 1 |
| 10 | `Maximilian` | 10 | 90.9% | 1 |
| 11 | `Maximiliano` | 11 | 100.0% | 1 |

**Specificity** is calculated as `(prefix_length / name_length) × 100%`.

The first two prefixes (`M`, `Ma`) match many names (62 and 53 in the 1k dataset). From `Max` onward, the prefix is specific enough to match only the single "Maximiliano" record.

Prefixes are generated in `src/lib.rs` using Unicode grapheme-aware segmentation:

```rust
pub fn prefijos(nombre: &str) -> Vec<String> {
    let graphemes: Vec<&str> = nombre.graphemes(true).collect();
    (1..=graphemes.len())
        .map(|len| graphemes[..len].concat())
        .collect()
}
```

This ensures correct handling of accented characters (é, ñ, ü) that are composed of multiple Unicode code points.

---

## Metrics Measured

Each prefix × dataset combination produces a single CSV row with these metrics:

| Column | Type | Description |
|--------|------|-------------|
| `dataset` | string | Dataset label (`1k`, `50k`, `500k`, `1m`, `10m`) |
| `nombre` | string | Target name (`Maximiliano`) |
| `prefijo` | string | Current prefix (`M`, `Ma`, ..., `Maximiliano`) |
| `matches` | integer | Count of names matching the prefix |
| `time_mean_ns` | float | Mean execution time in nanoseconds |
| `time_std_dev_ns` | float | Standard deviation across samples (ns) |
| `time_median_ns` | float | Median execution time (ns) |
| `time_min_ns` | float | Minimum execution time (ns) |
| `time_max_ns` | float | Maximum execution time (ns) |
| `throughput_elems_per_sec` | float | Elements processed per second |

**Total rows**: 11 prefixes × 5 datasets = **55 data rows** (+ 1 header = 56 lines in CSV)

---

## Output Files

### `bench7_output_set_size.csv`

The main CSV output containing all measurements. Located in the project root after running the benchmark.

```
bench7_output_set_size.csv
├── Header row (10 columns)
├── 1k dataset  (11 rows)
├── 50k dataset (11 rows)
├── 500k dataset (11 rows)
├── 1m dataset  (11 rows)
└── 10m dataset (11 rows)
```

### `graphs/bench7_*.png` — 15 graphs total

```
graphs/
├── bench7_1k_graph1.png      # Simple line
├── bench7_1k_graph2.png      # Dual axis
├── bench7_1k_graph3.png      # Full (error bars + throughput)
├── bench7_50k_graph1.png
├── bench7_50k_graph2.png
├── bench7_50k_graph3.png
├── bench7_500k_graph1.png
├── bench7_500k_graph2.png
├── bench7_500k_graph3.png
├── bench7_1m_graph1.png
├── bench7_1m_graph2.png
├── bench7_1m_graph3.png
├── bench7_10m_graph1.png
├── bench7_10m_graph2.png
└── bench7_10m_graph3.png
```

### `bench7_log.txt`

Execution log with timestamps, compilation output, and graph generation status.

### `final/`

Copies of the CSV and all PNG graphs for archival.

---

## Graphs Description

### Graph 1 — Simple Line

**Purpose**: Show the relationship between prefix specificity and execution time.

```
X axis: Prefix Specificity (%) → 0% to 100%
Y axis: Time (ms)
Line:   Blue line with circle markers
Labels: Each data point annotated with the prefix string
```

**What to look for**: Does execution time increase as specificity increases? Or does it stay constant (since regex scans all names regardless of match count)?

### Graph 2 — Dual Axis (Time + Matches)

**Purpose**: Correlate execution time with the number of matches.

```
Primary Y (left):  Time (ms) — blue line with markers
Secondary Y (right): Matches count — light blue bars
X axis: Prefix + Specificity % (categorical)
```

**What to look for**: Does higher match count correlate with higher execution time? For anchored regex, it shouldn't — the regex engine scans every string regardless.

### Graph 3 — Full (Error Bars + Throughput + Min/Max Band)

**Purpose**: Complete statistical picture with variance and throughput.

```
Primary Y (left):  Time (ms) — blue line with red error bars (std dev)
Secondary Y (right): Matches count — light blue bars
Min/Max band: Shaded light blue area between min and max times
Annotations: Throughput label "X.XX Melems/s" above each point
```

**What to look for**: How stable is the timing (small vs large std dev)? How does throughput scale with dataset size?

---

## Usage

### Quick run (recommended)

```bash
./scripts/run_bench7.sh
```

This automates the full pipeline:
1. Compiles and runs `bench7_regex_seq_full` via `cargo bench`
2. Generates 15 graphs via `scripts/generate_bench7_graphs.py`
3. Copies results to `final/`
4. Prints a summary with paths to all outputs

### Manual steps

```bash
# Step 1: Run the benchmark
cargo bench --bench bench7_regex_seq_full

# Step 2: Generate graphs (requires Python 3 + matplotlib + numpy)
python3 scripts/generate_bench7_graphs.py

# Step 3 (optional): Copy to final/
cp bench7_output_set_size.csv final/
cp graphs/bench7_*.png final/
```

### Run only specific dataset

To benchmark a single dataset, modify the `datasets` array in `benches/bench7_regex_seq_full.rs` and re-run.

---

## Expected Results

### Scaling with dataset size

Execution time scales **linearly** with dataset size because the regex engine scans every name sequentially:

| Dataset | Records | Expected relative time |
|---------|---------|----------------------|
| 1k | ~1,000 | 1× (baseline) |
| 50k | ~50,000 | ~50× |
| 500k | ~500,000 | ~500× |
| 1m | ~1,000,000 | ~1,000× |
| 10m | ~10,000,000 | ~10,000× |

For the 1k dataset, expect ~40-50 µs per prefix. For 10m, expect ~15-20 ms per prefix.

### Specificity vs matching time

For anchored regex (`^prefix`), execution time should remain **roughly constant** across all prefixes within a dataset. The regex engine tests every string regardless of whether it matches — the `is_match` call returns early on the first character mismatch, but the engine still visits each string.

The main time variation comes from:
- **CPU cache effects**: shorter prefixes may have slightly different branch prediction behavior
- **System load**: minor variance between samples

The number of matches varies dramatically (62 for `M` → 1 for `Max` onward), but this should have minimal impact on execution time for anchored regex.

### Throughput

Throughput (elements/second) should remain stable across prefixes for a given dataset, since the algorithm visits every element. Expect:
- 1k dataset: ~20-30 Melems/s
- 50k dataset: ~30-40 Melems/s
- 10m dataset: ~500-600 Melems/s (better cache utilization at scale)

---

## File Structure

```
filter_benchmarks/
├── benches/
│   └── bench7_regex_seq_full.rs    # Benchmark definition
├── data/
│   ├── dataset_pequeño.csv         # 1K records
│   ├── dataset_mediano.csv         # 50K records
│   ├── dataset_grande.csv          # 500K records
│   ├── dataset_1m.csv              # 1M records
│   └── dataset_10m.csv             # 10M records
├── scripts/
│   ├── run_bench7.sh               # Automated runner
│   └── generate_bench7_graphs.py   # Graph generator
├── src/
│   └── lib.rs                      # contar_regex implementation
├── graphs/
│   └── bench7_*.png                # 15 output graphs
├── bench7_output_set_size.csv      # Raw measurements
├── bench7_log.txt                  # Execution log
└── final/                          # Archived results
```
