use filter_benchmarks::{cargar_nombres, contar_regex, prefijos};
use serde::Serialize;
use std::collections::HashMap;

#[derive(Serialize)]
struct CountEntry {
    prefix: String,
    prefix_len: usize,
    count: usize,
}

#[derive(Serialize)]
struct NameCounts {
    full_name_len: usize,
    entries: Vec<CountEntry>,
}

#[derive(Serialize)]
struct DatasetCounts {
    dataset_size: usize,
    names: HashMap<String, NameCounts>,
}

fn main() {
    let names_objetivo = ["Aldair", "Edinson", "Ahilton", "Renzo", "Maite"];

    let datasets = [
        ("pequeño", "data/dataset_pequeño.csv"),
        ("mediano", "data/dataset_mediano.csv"),
        ("grande", "data/dataset_grande.csv"),
    ];

    let mut all_counts: HashMap<String, DatasetCounts> = HashMap::new();

    for (ds_name, ds_path) in &datasets {
        let nombres = cargar_nombres(ds_path);
        let dataset_size = nombres.len();

        let mut names_map = HashMap::new();

        for nombre in &names_objetivo {
            let prefijos_a_probar = prefijos(nombre);
            let full_name_len = nombre.len();

            let entries: Vec<CountEntry> = prefijos_a_probar
                .iter()
                .map(|p| CountEntry {
                    prefix: p.clone(),
                    prefix_len: p.len(),
                    count: contar_regex(&nombres, p),
                })
                .collect();

            names_map.insert(
                nombre.to_string(),
                NameCounts {
                    full_name_len,
                    entries,
                },
            );
        }

        all_counts.insert(
            ds_name.to_string(),
            DatasetCounts {
                dataset_size,
                names: names_map,
            },
        );
    }

    let json = serde_json::to_string_pretty(&all_counts).unwrap();
    println!("{json}");
}
