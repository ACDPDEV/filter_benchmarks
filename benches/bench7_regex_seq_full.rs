use criterion::{criterion_group, criterion_main, BenchmarkId, Criterion, Throughput};
use filter_benchmarks::{cargar_nombres, contar_regex, prefijos};
use std::fs::File;
use std::io::Write;
use std::time::Instant;

/// Benchmark 7
/// -----------
/// Extends bench6 (single 100M dataset) to 5 datasets:
/// 1K, 50K, 500K, 1M, 10M rows.
/// Single algorithm (regex seq, case-insensitive, anchored to start).
/// For "Maximiliano" (11 chars) measures search time for each
/// progressive prefix. Sequential version only, no rayon.
fn bench_regex_maximiliano(c: &mut Criterion) {
    let nombre = "Maximiliano";
    let prefijos_a_probar = prefijos(nombre);

    let datasets = [
        ("1k", "data/dataset_peque\u{f1}o.csv"),
        ("50k", "data/dataset_mediano.csv"),
        ("500k", "data/dataset_grande.csv"),
        ("1m", "data/dataset_1m.csv"),
        ("10m", "data/dataset_10m.csv"),
    ];

    let mut file = File::create("bench7_output_set_size.csv").unwrap();
    writeln!(
        file,
        "dataset,nombre,prefijo,matches,time_mean_ns,time_std_dev_ns,time_median_ns,time_min_ns,time_max_ns,throughput_elems_per_sec"
    )
    .unwrap();

    for (etiqueta, ruta) in &datasets {
        let nombres = cargar_nombres(ruta);
        let num_elements = nombres.len() as f64;

        let mut group = c.benchmark_group(format!(
            "bench7_regex_seq_{etiqueta}_Maximiliano"
        ));
        group.throughput(Throughput::Elements(nombres.len() as u64));
        group.sample_size(10);

        for prefijo in &prefijos_a_probar {
            // Criterion benchmark (for plots and its own analysis)
            group.bench_with_input(
                BenchmarkId::new("regex_seq", prefijo),
                prefijo,
                |b, prefijo| b.iter(|| contar_regex(&nombres, prefijo)),
            );

            // Manual timing to capture metrics for CSV
            let matches = contar_regex(&nombres, prefijo);
            let sample_count = 10;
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
                (durations[durations.len() / 2 - 1] + durations[durations.len() / 2]) as f64 / 2.0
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
                etiqueta,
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

criterion_group!(benches, bench_regex_maximiliano);
criterion_main!(benches);
