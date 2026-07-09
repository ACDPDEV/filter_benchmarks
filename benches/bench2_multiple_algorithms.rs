use criterion::{criterion_group, criterion_main, BenchmarkId, Criterion, Throughput};
use filter_benchmarks::{
    cargar_nombres, contar_contains, contar_contains_par, contar_regex, contar_regex_par,
    contar_starts_with, contar_starts_with_par, prefijos,
};

/// Benchmark 2
/// -----------
/// Compara 3 algoritmos distintos sobre los 3 datasets:
///   1. Regex (anclado al inicio, case-insensitive)
///   2. Comparación directa con starts_with
///   3. Contains simple
/// Cada algoritmo tiene versión secuencial y paralela (rayon).
fn bench_algoritmos_progresivo(c: &mut Criterion) {
    let nombres_objetivo = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"];

    let datasets = [
        ("pequeño", "data/dataset_pequeño.csv"),
        ("mediano", "data/dataset_mediano.csv"),
        ("grande", "data/dataset_grande.csv"),
    ];

    for (ds_name, ds_path) in &datasets {
        let nombres = cargar_nombres(ds_path);

        for nombre in &nombres_objetivo {
            let prefijos_a_probar = prefijos(nombre);

            let mut group = c.benchmark_group(format!(
                "bench2_algoritmos_{}_{}",
                ds_name, nombre
            ));
            group.throughput(Throughput::Elements(nombres.len() as u64));
            group.sample_size(25);

            for prefijo in &prefijos_a_probar {
                // Regex
                group.bench_with_input(
                    BenchmarkId::new("regex_seq", prefijo),
                    prefijo,
                    |b, prefijo| b.iter(|| contar_regex(&nombres, prefijo)),
                );
                group.bench_with_input(
                    BenchmarkId::new("regex_par", prefijo),
                    prefijo,
                    |b, prefijo| b.iter(|| contar_regex_par(&nombres, prefijo)),
                );

                // Starts_with
                group.bench_with_input(
                    BenchmarkId::new("starts_with_seq", prefijo),
                    prefijo,
                    |b, prefijo| b.iter(|| contar_starts_with(&nombres, prefijo)),
                );
                group.bench_with_input(
                    BenchmarkId::new("starts_with_par", prefijo),
                    prefijo,
                    |b, prefijo| b.iter(|| contar_starts_with_par(&nombres, prefijo)),
                );

                // Contains
                group.bench_with_input(
                    BenchmarkId::new("contains_seq", prefijo),
                    prefijo,
                    |b, prefijo| b.iter(|| contar_contains(&nombres, prefijo)),
                );
                group.bench_with_input(
                    BenchmarkId::new("contains_par", prefijo),
                    prefijo,
                    |b, prefijo| b.iter(|| contar_contains_par(&nombres, prefijo)),
                );
            }
            group.finish();
        }
    }
}

criterion_group!(benches, bench_algoritmos_progresivo);
criterion_main!(benches);
