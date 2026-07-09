use criterion::{criterion_group, criterion_main, BenchmarkId, Criterion, Throughput};
use filter_benchmarks::{cargar_nombres, contar_regex, contar_regex_par, prefijos};

/// Benchmark 1
/// -----------
/// Un solo algoritmo (regex, case-insensitive, anclado al inicio) evaluado
/// sobre 3 datasets de distinto tamaño. Para cada dataset se mide el tiempo
/// de búsqueda con cada prefijo progresivo de 5 nombres distintos.
/// Se comparan versiones secuencial y paralela lado a lado.
fn bench_regex_progresivo(c: &mut Criterion) {
    let nombres_objetivo = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"];

    let datasets = [
        ("pequeño", "data/dataset_pequeño.csv"),
        ("mediano", "data/dataset_mediano.csv"),
        ("grande", "data/dataset_grande.csv"),
    ];

    for (etiqueta_dataset, ruta) in datasets {
        let nombres = cargar_nombres(ruta);

        for nombre in &nombres_objetivo {
            let prefijos_a_probar = prefijos(nombre);

            let mut group = c.benchmark_group(format!(
                "bench1_regex_{etiqueta_dataset}_{nombre}"
            ));
            group.throughput(Throughput::Elements(nombres.len() as u64));
            group.sample_size(25);

            for prefijo in &prefijos_a_probar {
                group.bench_with_input(
                    BenchmarkId::new("regex_seq", prefijo),
                    prefijo,
                    |b, prefijo| {
                        b.iter(|| contar_regex(&nombres, prefijo));
                    },
                );
                group.bench_with_input(
                    BenchmarkId::new("regex_par", prefijo),
                    prefijo,
                    |b, prefijo| {
                        b.iter(|| contar_regex_par(&nombres, prefijo));
                    },
                );
            }
            group.finish();
        }
    }
}

criterion_group!(benches, bench_regex_progresivo);
criterion_main!(benches);
