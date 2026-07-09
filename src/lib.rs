use rayon::prelude::*;
use serde::Deserialize;
use std::path::Path;
use unicode_segmentation::UnicodeSegmentation;

/// Estructura de un registro del CSV (nombre + un par de campos extra
/// para que el dataset se parezca a uno real).
#[derive(Debug, Deserialize, Clone)]
pub struct Persona {
    pub nombre: String,
    pub edad: u8,
    pub ciudad: String,
}

/// Carga un CSV y devuelve solo la columna de nombres como Vec<String>.
/// Se usa Vec<String> (en vez de iterar el CSV cada vez) para que el
/// tiempo de benchmark mida solo el algoritmo de filtrado, no el parseo.
pub fn cargar_nombres<P: AsRef<Path>>(ruta: P) -> Vec<String> {
    let mut rdr = csv::Reader::from_path(ruta).expect("no se pudo abrir el CSV");
    rdr.deserialize::<Persona>()
        .map(|r| r.expect("fila CSV inválida").nombre)
        .collect()
}

/// Genera las variantes progresivas de un nombre: "Vanessa" -> ["V","Va","Van",...,"Vanessa"]
/// Usa graphemes Unicode para manejar correctamente caracteres como "é" (e + ́) o "ñ".
pub fn prefijos(nombre: &str) -> Vec<String> {
    let graphemes: Vec<&str> = nombre.graphemes(true).collect();
    (1..=graphemes.len())
        .map(|len| graphemes[..len].concat())
        .collect()
}

// ---------- Algoritmos de filtrado ----------

/// 1. Regex (case-insensitive), ancla al inicio del nombre: busca nombres que EMPIEZAN con el prefijo.
pub fn contar_regex(nombres: &[String], prefijo: &str) -> usize {
    let patron = format!("(?i)^{}", regex::escape(prefijo));
    let re = regex::Regex::new(&patron).unwrap();
    nombres.iter().filter(|n| re.is_match(n)).count()
}

/// 2. Comparación directa con starts_with (case-insensitive manual).
pub fn contar_starts_with(nombres: &[String], prefijo: &str) -> usize {
    let prefijo_lower = prefijo.to_lowercase();
    nombres
        .iter()
        .filter(|n| n.to_lowercase().starts_with(&prefijo_lower))
        .count()
}

/// 3. Contains simple (no ancla al inicio, busca el prefijo en cualquier posición).
pub fn contar_contains(nombres: &[String], prefijo: &str) -> usize {
    let prefijo_lower = prefijo.to_lowercase();
    nombres
        .iter()
        .filter(|n| n.to_lowercase().contains(&prefijo_lower))
        .count()
}

/// Cuenta coincidencias para un patrón de regex arbitrario (case-insensitive).
/// Se usa en el benchmark 3 para comparar patrones genéricos vs específicos.
/// El patrón se recibe ya armado (sin el prefijo "(?i)"), esta función lo agrega.
pub fn contar_patron(nombres: &[String], patron: &str) -> usize {
    let re = regex::Regex::new(&format!("(?i){patron}")).unwrap();
    nombres.iter().filter(|n| re.is_match(n)).count()
}

// ---------- Algoritmos paralelos (rayon) ----------

/// 1b. Regex paralelo (case-insensitive), ancla al inicio del nombre.
pub fn contar_regex_par(nombres: &[String], prefijo: &str) -> usize {
    let patron = format!("(?i)^{}", regex::escape(prefijo));
    let re = regex::Regex::new(&patron).unwrap();
    nombres.par_iter().filter(|n| re.is_match(n)).count()
}

/// 2b. starts_with paralelo (case-insensitive manual).
pub fn contar_starts_with_par(nombres: &[String], prefijo: &str) -> usize {
    let prefijo_lower = prefijo.to_lowercase();
    nombres
        .par_iter()
        .filter(|n| n.to_lowercase().starts_with(&prefijo_lower))
        .count()
}

/// 3b. Contains paralelo (busca el prefijo en cualquier posición).
pub fn contar_contains_par(nombres: &[String], prefijo: &str) -> usize {
    let prefijo_lower = prefijo.to_lowercase();
    nombres
        .par_iter()
        .filter(|n| n.to_lowercase().contains(&prefijo_lower))
        .count()
}

/// 4b. Patrón regex arbitrario paralelo (case-insensitive).
pub fn contar_patron_par(nombres: &[String], patron: &str) -> usize {
    let re = regex::Regex::new(&format!("(?i){patron}")).unwrap();
    nombres.par_iter().filter(|n| re.is_match(n)).count()
}

// ---------- Tests ----------

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn prefijos_renzo() {
        let result = prefijos("Renzo");
        assert_eq!(result, vec!["R", "Re", "Ren", "Renz", "Renzo"]);
    }

    #[test]
    fn prefijos_vanessa() {
        let result = prefijos("Vanessa");
        assert_eq!(
            result,
            vec!["V", "Va", "Van", "Vane", "Vanes", "Vaness", "Vanessa"]
        );
    }

    #[test]
    fn prefijos_aldair() {
        let result = prefijos("Aldair");
        assert_eq!(result, vec!["A", "Al", "Ald", "Alda", "Aldai", "Aldair"]);
    }

    #[test]
    fn prefijos_edinson() {
        let result = prefijos("Edinson");
        assert_eq!(
            result,
            vec!["E", "Ed", "Edi", "Edin", "Edins", "Edinso", "Edinson"]
        );
    }

    #[test]
    fn prefijos_ahilton() {
        let result = prefijos("Ahilton");
        assert_eq!(
            result,
            vec!["A", "Ah", "Ahi", "Ahil", "Ahilt", "Ahilto", "Ahilton"]
        );
    }

    #[test]
    fn prefijos_maite() {
        let result = prefijos("Maite");
        assert_eq!(result, vec!["M", "Ma", "Mai", "Mait", "Maite"]);
    }

    #[test]
    fn prefijos_caracter_unico() {
        let result = prefijos("A");
        assert_eq!(result, vec!["A"]);
    }

    #[test]
    fn prefijos_vacio() {
        let result = prefijos("");
        assert!(result.is_empty());
    }

    #[test]
    fn prefijos_unicode_tilde_precompuesta() {
        // "José" con é precompuesto (U+00E9)
        let result = prefijos("José");
        assert_eq!(result, vec!["J", "Jo", "Jos", "José"]);
    }

    #[test]
    fn prefijos_unicode_tilde_combinada() {
        // "José" con e + ́ (U+0065 + U+0301) — dos graphemes que parecen uno
        let nombre = "Jos\u{0065}\u{0301}"; // "Jose" + combining acute
        let result = prefijos(nombre);
        // Contar graphemes reales
        let grapheme_count = nombre.graphemes(true).count();
        // Debería generar N prefijos donde N = número de graphemes
        assert_eq!(result.len(), grapheme_count);
        // El último prefijo debería ser igual al nombre original
        assert_eq!(result.last().unwrap(), nombre);
    }

    #[test]
    fn prefijos_avanza_un_grapheme_a_la_vez() {
        // Verificar que cada prefijo tieneexactamente un grapheme más que el anterior
        let nombres = ["Renzo", "Vanessa", "Aldair", "Ahilton", "Maite"];
        for nombre in &nombres {
            let prefs = prefijos(nombre);
            let grapheme_count: Vec<usize> = nombre.graphemes(true).map(|g| g.len()).collect();
            // Cada prefijo i debe tener exactamente sum(grapheme_count[..i+1]) bytes
            for (i, pref) in prefs.iter().enumerate() {
                let expected_len: usize = grapheme_count[..=i].iter().sum();
                assert_eq!(
                    pref.len(),
                    expected_len,
                    "Prefijo {} de '{}' tiene {} bytes, esperaba {}",
                    i,
                    nombre,
                    pref.len(),
                    expected_len
                );
            }
        }
    }
}
