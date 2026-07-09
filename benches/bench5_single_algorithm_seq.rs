use criterion::{criterion_group, criterion_main, BenchmarkId, Criterion, Throughput};
use filter_benchmarks::{cargar_nombres, contar_regex, prefijos};
use std::fs::File;
use std::io::Write;
use std::time::Instant;

/// Benchmark 5
/// -----------
/// Un solo algoritmo (regex, case-insensitive, anclado al inicio) evaluado
/// sobre 3 datasets de distinto tamaño. Solo version SECUENCIAL.
/// Para cada dataset se mide el tiempo de búsqueda con cada prefijo
/// progresivo de 5 nombres distintos.
fn bench_regex_progresivo(c: &mut Criterion) {
    let nombres_objetivo = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"];

    let datasets = [
        ("pequeño", "data/dataset_pequeño.csv"),
        ("mediano", "data/dataset_mediano.csv"),
        ("grande", "data/dataset_grande.csv"),
    ];

    let mut file = File::create("bench5_output_set_size.csv").unwrap();
    writeln!(file, "dataset,nombre,prefijo,matches,time_mean_ns,time_std_dev_ns,time_median_ns,time_min_ns,time_max_ns,throughput_elems_per_sec").unwrap();

    for (etiqueta_dataset, ruta) in datasets {
        let nombres = cargar_nombres(ruta);
        let num_elements = nombres.len() as f64;

        for nombre in &nombres_objetivo {
            let prefijos_a_probar = prefijos(nombre);

            let mut group = c.benchmark_group(format!(
                "bench5_regex_{etiqueta_dataset}_{nombre}"
            ));
            group.throughput(Throughput::Elements(nombres.len() as u64));
            group.sample_size(25);

            for prefijo in &prefijos_a_probar {
                // Criterion benchmark (for plots and its own analysis)
                group.bench_with_input(
                    BenchmarkId::new("regex_seq", prefijo),
                    prefijo,
                    |b, prefijo| {
                        b.iter(|| contar_regex(&nombres, prefijo));
                    },
                );

                // Manual timing to capture metrics for CSV
                let matches = contar_regex(&nombres, prefijo);
                let sample_count = 25;
                let mut durations: Vec<u128> = Vec::with_capacity(sample_count);

                // Warm up
                for _ in 0..3 {
                    let _ = contar_regex(&nombres, prefijo);
                }

                for _ in 0..sample_count {
                    let start = Instant::now();
                    let _ = contar_regex(&nombres, prefijo);
                    durations.push(start.elapsed().as_nanos());
                }

                durations.sort_unstable();

                let sum: u128 = durations.iter().sum();
                let mean_ns = sum as f64 / durations.len() as f64;
                let min_ns = durations[0] as f64;
                let max_ns = durations[durations.len() - 1] as f64;
                let median_ns = if durations.len() % 2 == 0 {
                    (durations[durations.len() / 2 - 1] + durations[durations.len() / 2]) as f64
                        / 2.0
                } else {
                    durations[durations.len() / 2] as f64
                };
                let variance: f64 = durations
                    .iter()
                    .map(|&d| {
                        let diff = d as f64 - mean_ns;
                        diff * diff
                    })
                    .sum::<f64>()
                    / durations.len() as f64;
                let std_dev_ns = variance.sqrt();
                let throughput_elems_per_sec = num_elements / (mean_ns / 1_000_000_000.0);

                writeln!(
                    file,
                    "{},{},{},{},{},{},{},{},{},{}",
                    etiqueta_dataset,
                    nombre,
                    prefijo,
                    matches,
                    mean_ns,
                    std_dev_ns,
                    median_ns,
                    min_ns,
                    max_ns,
                    throughput_elems_per_sec,
                )
                .unwrap();
            }
            group.finish();
        }
    }
}

criterion_group!(benches, bench_regex_progresivo);
criterion_main!(benches);
