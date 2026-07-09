# filter_benchmarks

Tres benchmarks en Rust + Criterion para comparar algoritmos de filtrado de
nombres, buscando de forma progresiva: `R`, `Re`, `Ren`, ... hasta `Renzo`
(y otros 4 nombres objetivo).

## Estructura

```
filter_benchmarks/
├── Cargo.toml
├── src/
│   ├── lib.rs                  # carga de CSV + algoritmos de filtrado
│   └── bin/generate_data.rs    # genera los 3 datasets CSV
├── benches/
│   ├── bench1_single_algorithm.rs     # 1 algoritmo (regex) x 3 datasets
│   ├── bench2_multiple_algorithms.rs  # regex vs starts_with vs contains
│   └── bench3_regex_patterns.rs       # patrones genéricos vs específicos
├── scripts/
│   ├── run_all.sh                     # automatiza: bench → guardar → gráficas
│   ├── generate_graphs.py             # parsea log y genera gráficas PNG
│   └── generate_regex_only_graphs.py  # gráficas regex-only con doble eje Y
├── final/                             # resultados guardados + gráficas
└── data/                              # datasets CSV (se genera)
```

## Requisitos

- Rust 1.75+
- Python 3 + matplotlib (para generar gráficas)

## Uso rápido

```bash
# Modo rápido: solo bench2 en dataset pequeño
./scripts/run_all.sh --fast

# Modo completo: bench1 + bench2 + gráficas
./scripts/run_all.sh
```

## Uso manual

```bash
# 1. Generar los 3 datasets CSV (pequeño=1,000, mediano=50,000, grande=500,000 filas)
cargo run --release --bin generate_data

# 2. Correr cada benchmark
cargo bench --bench bench1_single_algorithm
cargo bench --bench bench2_multiple_algorithms
cargo bench --bench bench3_regex_patterns
```

## Nombres objetivo

Los benchmarks evalúan prefijos progresivos de 5 nombres:
`Aldair`, `Edinson`, `Ahilton`, `Renzo`, `Maite`.

Estos siempre aparecen al menos una vez en cada dataset. El resto de nombres
es completamente random.

## Qué mide cada benchmark

- **Benchmark 1**: un solo algoritmo (regex `^prefijo`, case-insensitive)
  evaluado en los 3 datasets (pequeño/mediano/grande), un tiempo por cada
  prefijo progresivo de los 5 nombres.
- **Benchmark 2**: los mismos prefijos progresivos, pero comparando 3
  algoritmos: regex anclado, `starts_with` y `contains`.
- **Benchmark 3**: 7 patrones de regex sobre el dataset mediano,
  ordenados de más genérico (`.*`) a más específico (`^Vanessa$`).

## Personalizar

- Cambia los nombres objetivo editando `NOMBRES_OBJETIVO` en `src/bin/generate_data.rs`.
- Ajusta tamaños de dataset en `src/bin/generate_data.rs`.
- Agrega más algoritmos en `src/lib.rs`.
