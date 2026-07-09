use rand::seq::SliceRandom;
use rand::Rng;
use std::error::Error;

const NOMBRES_BASE: &[&str] = &[
    "Valentina", "Valeria", "Victoria", "Vanessa", "Veronica", "Vicente",
    "Ana", "Andrea", "Andres", "Antonio", "Alejandro", "Alejandra",
    "Carlos", "Carla", "Camila", "Cristian", "Cesar",
    "Daniel", "Diana", "Diego", "David",
    "Elena", "Eduardo", "Esteban", "Emilia",
    "Fernando", "Fernanda", "Francisco",
    "Gabriel", "Gabriela", "Gonzalo",
    "Hugo", "Helena",
    "Ivan", "Ines",
    "Javier", "Jose", "Juana", "Julia",
    "Karla", "Kevin",
    "Luis", "Lucia", "Laura",
    "Manuel", "Maria", "Mateo", "Miguel",
    "Natalia", "Nicolas",
    "Oscar", "Olga",
    "Pedro", "Patricia", "Paula",
    "Ricardo", "Rosa", "Roberto",
    "Sofia", "Santiago", "Sebastian",
    "Tomas", "Teresa",
    "Ursula",
    "Vanesa", "Vania",
    "Ximena",
    "Yolanda",
    "Zoe",
];

const CIUDADES: &[&str] = &[
    "Trujillo", "Lima", "Arequipa", "Cusco", "Chiclayo", "Piura",
];

/// Nombres que siempre deben aparecer al menos una vez en cada dataset.
const NOMBRES_OBJETIVO: &[&str] = &[
    "Aldair", "Edinson", "Ahilton", "Renzo", "Maite", "Maximiliano",
];

/// Genera un CSV con `n` filas. Los 5 nombres objetivo siempre aparecen
/// al menos una vez; el resto es completamente random.
fn generar_csv(ruta: &str, n: usize) -> Result<(), Box<dyn Error>> {
    let mut rng = rand::thread_rng();
    let mut wtr = csv::Writer::from_path(ruta)?;
    wtr.write_record(["nombre", "edad", "ciudad"])?;

    // 1. Asegurar que los nombres objetivo aparezcan al menos una vez
    let garantizados = NOMBRES_OBJETIVO.len().min(n);
    for nombre in &NOMBRES_OBJETIVO[..garantizados] {
        let edad: u8 = rng.gen_range(18..70);
        let ciudad = CIUDADES.choose(&mut rng).unwrap();
        wtr.write_record([*nombre, &edad.to_string(), ciudad])?;
    }

    // 2. El resto完全amente random de NOMBRES_BASE
    for _ in garantizados..n {
        let nombre = NOMBRES_BASE.choose(&mut rng).unwrap();
        let edad: u8 = rng.gen_range(18..70);
        let ciudad = CIUDADES.choose(&mut rng).unwrap();
        wtr.write_record([*nombre, &edad.to_string(), ciudad])?;
    }

    wtr.flush()?;
    println!("Generado {ruta} con {n} filas ({garantizados} nombres objetivo garantizados)");
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    std::fs::create_dir_all("data")?;
    generar_csv("data/dataset_pequeño.csv", 1_000)?;
    generar_csv("data/dataset_mediano.csv", 50_000)?;
    generar_csv("data/dataset_grande.csv", 500_000)?;
    generar_csv("data/dataset_1m.csv", 1_000_000)?;
    generar_csv("data/dataset_10m.csv", 10_000_000)?;
    generar_csv("data/dataset_100m.csv", 100_000_000)?;
    Ok(())
}
