use serde::{Deserialize, Serialize};
use std::{env, fs};

const TOKEN_FILE: &str = ".pulse_token";

#[derive(Debug, Deserialize)]
struct Entry {
    id: u32,
    title: String,
    category: String,
    created_at: String,
}

#[derive(Debug, Deserialize)]
struct EntriesResponse {
    entries: Vec<Entry>,
}

#[derive(Debug, Serialize)]
struct NewEntry<'a> {
    title: &'a str,
    category: &'a str,
}

#[derive(Debug, Serialize)]
struct UpdateEntry<'a> {
    #[serde(skip_serializing_if = "Option::is_none")]
    title: Option<&'a str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    category: Option<&'a str>,
}

#[derive(Debug, Serialize)]
struct LoginRequest<'a> {
    username: &'a str,
    password: &'a str,
}

#[derive(Debug, Deserialize)]
struct LoginResponse {
    token: String,
    username: String,
}


#[derive(Debug, PartialEq)]
enum Command {
    Login { username: String, password: String },
    List { category: Option<String> },
    Add { title: String, category: String },
    Edit { id: u32, title: String, category: Option<String> },
    Delete { id: u32 },
    Import { file_path: String },
    Help,
}


fn parse_args(args: &[String]) -> Command {
    match args.get(1).map(|s| s.as_str()) {
        Some("login") => match (args.get(2), args.get(3)) {
            (Some(u), Some(p)) => Command::Login {
                username: u.clone(),
                password: p.clone(),
            },
            _ => Command::Help,
        },
        Some("list") => Command::List {
            category: args.get(2).cloned(),
        },
        Some("add") => {
            let title = args.get(2).cloned().unwrap_or_else(|| "Untitled CLI Note".to_string());
            let category = args.get(3).cloned().unwrap_or_else(|| "RustCLI".to_string());
            Command::Add { title, category }
        }
        Some("edit") => match (args.get(2).and_then(|s| s.parse::<u32>().ok()), args.get(3)) {
            (Some(id), Some(title)) => Command::Edit {
                id,
                title: title.clone(),
                category: args.get(4).cloned(),
            },
            _ => Command::Help,
        },
        Some("delete") => match args.get(2).and_then(|s| s.parse::<u32>().ok()) {
            Some(id) => Command::Delete { id },
            None => Command::Help,
        },
        Some("import") => match args.get(2) {
            Some(path) => Command::Import {
                file_path: path.clone(),
            },
            None => Command::Help,
        },
        _ => Command::Help,
    }
}



fn load_token() -> Result<String, Box<dyn std::error::Error>> {
    let token = fs::read_to_string(TOKEN_FILE)
        .map_err(|_| "Not logged in. Run: cargo run -- login <username> <password>")?;
    Ok(token.trim().to_string())
}

fn login(base_url: &str, username: &str, password: &str) -> Result<(), Box<dyn std::error::Error>> {
    let url = format!("{}/api/login/", base_url);
    let resp: LoginResponse = minreq::post(&url)
        .with_json(&LoginRequest { username, password })?
        .send()?
        .json()?;

    fs::write(TOKEN_FILE, &resp.token)?;
    println!("Logged in as '{}'. Token saved to {}", resp.username, TOKEN_FILE);
    Ok(())
}

fn list_entries(base_url: &str, category: Option<&str>) -> Result<(), Box<dyn std::error::Error>> {
    let token = load_token()?;
    let url = match category {
        Some(cat) => format!("{}/api/entries/?category={}", base_url, cat),
        None => format!("{}/api/entries/", base_url),
    };

    let resp: EntriesResponse = minreq::get(&url)
        .with_header("Authorization", format!("Bearer {}", token))
        .send()?
        .json()?;

    println!("--- DevPulse Entries ---");
    for entry in resp.entries {
        println!("#{} [{}] {} ({})", entry.id, entry.category, entry.title, entry.created_at);
    }
    Ok(())
}

fn add_entry(base_url: &str, title: &str, category: &str) -> Result<(), Box<dyn std::error::Error>> {
    let token = load_token()?;
    let url = format!("{}/api/entries/", base_url);
    let payload = NewEntry { title, category };

    let created: Entry = minreq::post(&url)
        .with_header("Authorization", format!("Bearer {}", token))
        .with_json(&payload)?
        .send()?
        .json()?;

    println!("Added #{}: [{}] {}", created.id, created.category, created.title);
    Ok(())
}

fn edit_entry(
    base_url: &str,
    id: u32,
    title: &str,
    category: Option<&str>,
) -> Result<(), Box<dyn std::error::Error>> {
    let token = load_token()?;
    let url = format!("{}/api/entries/{}/", base_url, id);
    let payload = UpdateEntry {
        title: Some(title),
        category,
    };

    let resp = minreq::patch(&url)
        .with_header("Authorization", format!("Bearer {}", token))
        .with_json(&payload)?
        .send()?;

    if resp.status_code == 200 {
        let updated: Entry = resp.json()?;
        println!("Updated #{}: [{}] {}", updated.id, updated.category, updated.title);
    } else {
        println!("Failed to update #{} (HTTP {})", id, resp.status_code);
    }
    Ok(())
}

fn delete_entry(base_url: &str, id: u32) -> Result<(), Box<dyn std::error::Error>> {
    let token = load_token()?;
    let url = format!("{}/api/entries/{}/", base_url, id);
    let resp = minreq::delete(&url)
        .with_header("Authorization", format!("Bearer {}", token))
        .send()?;

    if resp.status_code == 200 {
        println!("Deleted entry #{}", id);
    } else {
        println!("Entry #{} not found or unauthorized (HTTP {})", id, resp.status_code);
    }
    Ok(())
}

#[derive(Debug, Serialize)]
struct BulkImportRequest<'a> {
    csv: &'a str,
}

#[derive(Debug, Deserialize)]
struct BulkImportResponse {
    imported: usize,
}

fn import_csv(base_url: &str, file_path: &str) -> Result<(), Box<dyn std::error::Error>> {
    let token = load_token()?;
    let content = fs::read_to_string(file_path)
        .map_err(|e| format!("Failed to read '{}': {}", file_path, e))?;

    let url = format!("{}/api/import/", base_url);
    let resp = minreq::post(&url)
        .with_header("Authorization", format!("Bearer {}", token))
        .with_json(&BulkImportRequest { csv: &content })?
        .send()?;

    if resp.status_code == 201 {
        let result: BulkImportResponse = resp.json()?;
        println!("Bulk-imported {} entries from '{}' in 1 request!", result.imported, file_path);
    } else {
        eprintln!("Import failed (HTTP {})", resp.status_code);
    }
    Ok(())
}


fn main() {
    let args: Vec<String> = env::args().collect();
    let base_url = "http://127.0.0.1:8000";

    let result = match parse_args(&args) {
        Command::Login { username, password } => login(base_url, &username, &password),
        Command::List { category } => list_entries(base_url, category.as_deref()),
        Command::Add { title, category } => add_entry(base_url, &title, &category),
        Command::Edit { id, title, category } => edit_entry(base_url, id, &title, category.as_deref()),
        Command::Delete { id } => delete_entry(base_url, id),
        Command::Import { file_path } => import_csv(base_url, &file_path),
        Command::Help => {
            println!("Usage:");
            println!("  cargo run -- login <username> <password>");
            println!("  cargo run -- list [category]");
            println!("  cargo run -- add \"My task\" \"Category\"");
            println!("  cargo run -- edit <id> \"New title\" [category]");
            println!("  cargo run -- delete <id>");
            println!("  cargo run -- import <file.csv>");
            Ok(())
        }
    };

    if let Err(err) = result {
        eprintln!("Error: {}", err);
    }
}

//test kit
#[cfg(test)]
mod tests {
    use super::*;

    fn to_args(items: &[&str]) -> Vec<String> {
        items.iter().map(|s| s.to_string()).collect()
    }


    #[test]
    fn test_parse_args_commands() {
        assert_eq!(
            parse_args(&to_args(&["pulse", "list", "Rust"])),
            Command::List {
                category: Some("Rust".to_string())
            }
        );

        assert_eq!(
            parse_args(&to_args(&["pulse", "edit", "42", "New Title"])),
            Command::Edit {
                id: 42,
                title: "New Title".to_string(),
                category: None,
            }
        );

        // Invalid numeric ID falls back safely to Help
        assert_eq!(
            parse_args(&to_args(&["pulse", "delete", "not_a_number"])),
            Command::Help
        );
    }
}
