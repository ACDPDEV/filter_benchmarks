use criterion::{criterion_group, criterion_main, BenchmarkId, Criterion, Throughput};
use filter_benchmarks::{cargar_nombres, contar_patron, contar_patron_par};

/// Benchmark 3
/// -----------
/// Compara distintos PATRONES de regex sobre el dataset mediano,
/// cada patrón en versión secuencial y paralela (rayon):
///
///   1. ".*"            -> matchea absolutamente todo (sin filtrado real)
///   2. ".*a.*"          -> cualquier nombre que contenga una 'a'
///   3. ".*an.*"         -> contiene "an"
///   4. ".*ane.*"        -> contiene "ane"
///   5. "^V.*a$"         -> empieza con V y termina con a
///   6. "^Van.*sa$"      -> empieza con Van y termina con sa
///   7. "^Vanessa$"      -> coincidencia exacta (el más específico posible)
fn bench_patrones_progresivos(c: &mut Criterion) {
    let patrones: Vec<(&str, &str)> = vec![
        ("01_generico_matchtodo", ".*"),
        ("02_contiene_a", ".*a.*"),
        ("03_contiene_an", ".*an.*"),
        ("04_contiene_ane", ".*ane.*"),
        ("05_empieza_V_termina_a", "^V.*a$"),
        ("06_empieza_Van_termina_sa", "^Van.*sa$"),
        ("07_exacto_vanessa", "^Vanessa$"),
    ];

    let nombres_objetivo = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"];
    let nombres = cargar_nombres("data/dataset_mediano.csv");

    for nombre in &nombres_objetivo {
        let mut group = c.benchmark_group(format!("bench3_patrones_{nombre}"));
        group.throughput(Throughput::Elements(nombres.len() as u64));
        group.sample_size(25);

        for (etiqueta, patron) in &patrones {
            group.bench_with_input(
                BenchmarkId::new(format!("{etiqueta}_seq"), patron),
                patron,
                |b, patron| b.iter(|| contar_patron(&nombres, patron)),
            );
            group.bench_with_input(
                BenchmarkId::new(format!("{etiqueta}_par"), patron),
                patron,
                |b, patron| b.iter(|| contar_patron_par(&nombres, patron)),
            );
        }
        group.finish();
    }
}

criterion_group!(benches, bench_patrones_progresivos);
criterion_main!(benches);
