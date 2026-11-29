use pyo3::prelude::*;
use std::collections::HashMap;

/// Parses raw CSV lines in Rust and returns a Python list of (title, category) tuples.
#[pyfunction]
fn parse_bulk_csv(raw_text: &str) -> Vec<(String, String)> {
    raw_text
        .lines()
        .filter_map(|line| {
            let trimmed = line.trim();
            if trimmed.is_empty() || trimmed.starts_with('#') {
                return None;
            }

            let (raw_title, raw_cat) = match trimmed.split_once(',') {
                Some((t, c)) => (t.trim(), Some(c.trim())),
                None => (trimmed, None),
            };

            if raw_title.is_empty() || raw_title.eq_ignore_ascii_case("title") {
                return None;
            }

            let category = raw_cat
                .filter(|c| !c.is_empty())
                .unwrap_or("Imported")
                .to_string();

            Some((raw_title.to_string(), category))
        })
        .collect()
}

/// Computes category counts and total word count in native Rust, returning a Python dict.
#[pyfunction]
fn compute_stats(
    py: Python<'_>,
    titles: Vec<String>,
    categories: Vec<String>,
) -> PyResult<PyObject> {
    let mut cat_counts: HashMap<String, usize> = HashMap::new();
    for cat in categories {
        *cat_counts.entry(cat).or_insert(0) += 1;
    }

    let total_words: usize = titles
        .iter()
        .map(|t| t.split_whitespace().count())
        .sum();

    let result = pyo3::types::PyDict::new_bound(py);
    result.set_item("total_entries", titles.len())?;
    result.set_item("total_words", total_words)?;
    result.set_item("by_category", cat_counts)?;

    Ok(result.into())
}

#[pymodule]
fn pulse_engine(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(parse_bulk_csv, m)?)?;
    m.add_function(wrap_pyfunction!(compute_stats, m)?)?;
    Ok(())
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_bulk_csv() {
        let input = "title,category\nShip PyO3, Rust\nSingle column\n# comment\n\n";
        let rows = parse_bulk_csv(input);
        assert_eq!(
            rows,
            vec![
                ("Ship PyO3".to_string(), "Rust".to_string()),
                ("Single column".to_string(), "Imported".to_string()),
            ]
        );
    }
}

