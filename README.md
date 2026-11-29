# DevPulse — Real-Time Multi-Language Full-Stack Tracker

A lightweight, real-time task, note, and developer log tracker combining **Python/Django**, **WebSockets**, **modular TypeScript**, a **native Rust CLI**, and a **PyO3 Rust-to-Python extension**. Engineered from the ground up to run smoothly on low-resource hardware (32-bit Linux `i686`, 3GB RAM) with zero runtime bloat.

## System Architecture

```text
+-------------------+     HTTP / JSON + WS      +---------------------------+

|  TypeScript UI    | <-----------------------> |  Django + Channels ASGI   |
|  (Native ES2020)  |   Bearer Auth & Live Push |  (Uvicorn + SQLite)       |
+-------------------+                           +-------------|-------------+
                                                              |
+-------------------+     HTTP / JSON                         | FFI (PyO3)

|  Rust CLI Client  | ----------------------------------------+
|  (minreq + serde) |   CRUD & Single-Request CSV             |
+-------------------+                                         v
                                                +---------------------------+

                                                |  pulse_engine (Rust)      |
                                                |  Native CSV & Analytics   |
                                                +---------------------------+
```

### Key Features & Tech Stack
* **Backend & Real-Time Sync (`Python + Django + Channels`):**
  * Stateless `Authorization: Bearer <token>` authentication with multi-user data isolation.
  * Full CRUD REST endpoints (`GET`, `POST`, `PATCH`, `DELETE`) with case-insensitive category filtering.
  * Real-time WebSocket broadcasting (`/ws/pulse/`) via `InMemoryChannelLayer` + Uvicorn (`wsproto`) so changes made in the CLI appear instantly in open browser tabs without refreshing.
* **Native Rust Extension (`PyO3 + Maturin`):**
  * Compiled Rust library (`pulse_engine`) imported directly into Django to execute high-speed CSV parsing (`parse_bulk_csv` -> `Entry.objects.bulk_create`) and live text/category analytics (`compute_stats`).
* **Frontend (`Modular TypeScript -> Native ES2020`):**
  * Clean separation of concerns across `types.ts`, `api.ts`, `ui.ts`, `ws.ts`, and `app.ts`.
  * Compiled directly to native ES2020 browser modules with zero bundler overhead, featuring inline editing (`PATCH`), live category filtering, and a real-time Rust-powered Stats Bar.
* **Systems CLI (`Rust i686`):**
  * Size-optimized native binary (`pulse-cli`) with pattern-matched subcommands (`login`, `list`, `add`, `edit`, `delete`, `import`) and defensive `Result`/`Option` error handling.

## Project Structure

```text
devpulse/
├── backend/              # Django project, REST API, WebSocket consumer & tests
│   ├── config/           # Settings, URLs, and ASGI routing
│   ├── tracker/          # Models, Bearer auth views, Channels consumer, tests
│   ├── templates/        # Single-page HTML shell
│   └── static/           # Custom dark-mode CSS & compiled ES2020 JS output
├── frontend/src/         # Modular TypeScript source (types, api, ui, ws, app)
├── pulse_engine/         # PyO3 native Rust extension for Python
└── pulse-cli/            # Standalone Rust CLI client
```

## Quick Start

### 1. Python Environment & Native Rust Extension (`PyO3`)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install django channels uvicorn wsproto "maturin>=1.5,<1.8"

cd pulse_engine
maturin develop --release
cd ..
```

### 2. Compile TypeScript Frontend
```bash
npm install
npx tsc
```

### 3. Initialize Database & Run ASGI Server
```bash
cd backend
python manage.py migrate
python manage.py createsuperuser
uvicorn config.asgi:application --reload --ws wsproto
```
Open `http://localhost:8000` in your browser and sign in with your superuser credentials.

### 4. Build & Use the Rust CLI
```bash
cd pulse-cli
cargo build --release
cp target/release/pulse-cli ~/.local/bin/

pulse-cli login <username> <password>
pulse-cli add "Shipped multi-language stack" "Milestone"
pulse-cli list
pulse-cli edit 1 "Updated title" "Done"
pulse-cli import sample.csv
pulse-cli delete 1
```

## Running Automated Tests

```bash
# Django API, Auth & PyO3 Integration Tests
cd backend && python manage.py test

# Rust CLI Unit Tests
cd pulse-cli && cargo test

# Rust PyO3 Extension Unit Tests
cd pulse_engine && cargo test
```
