Here is a complete engineering blueprint and architectural summary of DevPulse. You can save this directly into your repository as ARCHITECTURE.md to reference whenever you revisit the codebase or explain your design decisions in technical interviews.
+-------------------------------------------------------------------+

|                     CLIENT LAYER (Two Interfaces)                 |
|                                                                   |
|   [ Web Browser UI ]                      [ Terminal CLI ]        |
|   Modular TypeScript                      Native Rust Binary      |
|   (types, api, ui, app)                   (minreq + serde)        |
+-----------|---------------------------------------|---------------+

            |                                       |
            |  HTTP Requests (GET/POST/PATCH/DELETE)|
            |  Header: Authorization: Bearer <tok>  |
            |  Payload: application/json            |
            v                                       v
+-------------------------------------------------------------------+

|                     BACKEND LAYER (Django)                        |
|                                                                   |
|   1. URL Router (urls.py) -> Maps routes to views                 |
|   2. Auth Decorator (@token_required) -> Validates Bearer token   |
|   3. Business Logic (views.py) -> Filters/modifies user records   |
+-----------------------------------|-------------------------------+
                                    |
                                    | Django ORM (SQL Queries)
                                    v
+-------------------------------------------------------------------+

|                     STORAGE LAYER (SQLite)                        |
|                                                                   |
|   [ auth_user ] <---1:1---> [ tracker_usertoken ]                 |
|        |                                                          |
|       1:N                                                         |
|        v                                                          |
|   [ tracker_entry ] (id, user_id, title, category, created_at)    |
+-------------------------------------------------------------------+

1. The Core Problem & Engineering Constraints

When designing DevPulse, we started with three key goals and one strict hardware constraint:
• Skill Goals: Combine existing Python/Django skills, adapt JavaScript into strict TypeScript, and apply foundational Rust (struct, enum, Result, Option) in a single cohesive product.
• System Constraint: Everything had to run smoothly on a 32-bit Linux (i686) machine with 3GB RAM and Cargo 1.78.
How Constraints Shaped Our Architecture:
1. Database: Instead of running a heavy background Postgres server, we used SQLite (built into Python, ~0MB idle RAM).
2. Frontend Build Pipeline: Instead of Next.js, Webpack, or Vite (which require 64-bit native binaries like SWC/esbuild and consume hundreds of MBs of RAM), we pinned TypeScript 5.7.3 (pure JavaScript) and compiled straight to native ES2020 browser modules.
3. Rust Dependencies: Instead of heavy async runtimes (tokio) or crates requiring Edition 2024 (ureq -> idna_adapter), we used minreq (a tiny synchronous HTTP client) and wrote a zero-dependency CSV parser using Rust's standard library.

2. System Architecture & Data Flow

DevPulse follows a client-server REST architecture where one central Django backend serves two completely independent clients—a browser UI and a native terminal binary—over HTTP/JSON.
Show Code
Download diagram SVG

3. How Each Layer Works Under the Hood


A. Storage & Backend Layer (Python + Django + SQLite)

• Relational Data Modeling (models.py):
	• UserToken has a OneToOneField to Django's built-in User, generating a cryptographically secure 64-character hex string via secrets.token_hex.
	• Entry has a ForeignKey to User, guaranteeing multi-tenant data isolation—every query filters by user=request.user so users can never view or modify another user's records.
• Custom Middleware/Decorator Auth (views.py):
	• Instead of heavy third-party auth frameworks, @token_required intercepts incoming requests, extracts the Authorization: Bearer <token> header, looks up the matching UserToken using select_related("user") (avoiding an extra SQL query), and attaches request.user.
• RESTful Endpoints (urls.py):
	• POST /api/login/ — Verifies credentials via authenticate() and returns the user's token.
	• GET /api/entries/?category=X — Returns JSON list of entries, optionally filtered case-insensitively (category__iexact).
	• POST /api/entries/ — Validates JSON input and creates a new record (HTTP 201).
	• PATCH /api/entries/<id>/ — Partially updates title and/or category without overwriting untouched fields.
	• DELETE /api/entries/<id>/ — Removes the record if owned by the authenticated user.

B. Frontend Layer (Modular TypeScript -> Native ES2020)

Instead of a single monolithic script, the frontend is divided into four decoupled modules:
1. types.ts (Data Contracts): Defines strict interfaces (Entry, NewEntryPayload, UpdateEntryPayload using TypeScript's Partial<T> utility type) that mirror Django's JSON responses. If the backend schema changes, TypeScript catches mismatches at compile time.
2. api.ts (Network Abstraction): Uses a generic request<T>() wrapper around fetch(). It automatically reads the token from localStorage, injects the Authorization header, checks res.ok, and returns strongly typed promises.
3. ui.ts (Pure DOM Rendering): Receives data arrays and callback functions (onDelete, onUpdate) from app.ts. It never calls fetch() directly, keeping UI rendering completely separated from network logic. Each row manages its own local view/edit toggle state.
4. app.ts (State & Event Orchestrator): Connects DOM form submissions and button clicks to api.ts calls, then triggers refreshList() to re-render ui.ts.

C. Systems / CLI Layer (Rust i686 Binary)

The Rust CLI demonstrates how systems languages provide safety and speed when interacting with web APIs and local files:
• Type-Safe Command Routing (enum Command): parse_args() converts raw env::args() strings into structured variants (Login, List, Add, Edit, Delete, Import, Help). Rust's exhaustive match guarantees every possible command state is handled at compile time.
• Typed Serialization (serde):
	• #[derive(Deserialize)] automatically maps Django's JSON responses into Rust Entry structs.
	• #[serde(skip_serializing_if = "Option::is_none")] on UpdateEntry omits category from the outgoing PATCH JSON when the user only updates the title.
• Defensive Parsing (Option & Result):
	• parse_csv_line() returns Option<CsvRow>, cleanly skipping blank lines, comments (#), and header rows (title,category), while defaulting missing categories via .unwrap_or("Imported").
	• File I/O and network errors bubble up cleanly via the ? operator (Result<T, Box<dyn Error>>) to a single error handler in main().

4. Chronological Roadmap of How We Built It

1. Foundation (Steps 1–2): Set up Django + SQLite API endpoints and compiled TypeScript 5.7.3 into Django's static/js/ folder using native ES modules.
2. Cross-Language Bridge (Step 3): Built pulse-cli in Rust using minreq and serde to talk to Django's local HTTP server.
3. Full CRUD & Refactoring: Added category filtering (?category=) and DELETE endpoints, then refactored monolithic TypeScript into types.ts, api.ts, ui.ts, and app.ts.
4. Security & Multi-User Isolation: Added UserToken, @token_required, browser localStorage login, and CLI .pulse_token persistence.
5. Bulk Data & Inline UI: Built the zero-dependency Rust CSV importer (import <file.csv>), PATCH inline editing in TypeScript, edit subcommand in Rust, and custom dark-mode CSS.
6. Verification & Packaging: Wrote isolated unit/integration tests (python manage.py test and cargo test), compiled a size-optimized release binary (opt-level = "z", lto = true, strip = true), and structured the repo for GitHub.

5. Key Concepts to Review & Reuse in Future Projects

• API Contracts: Always design your JSON request/response shapes first—they act as the shared contract between Python models, TypeScript interfaces, and Rust structs.
• Separation of Concerns: Keeping network calls (api.ts), DOM updates (ui.ts), and event wiring (app.ts) in separate files makes debugging and adding features dramatically easier.
• Pragmatic Tool Selection: Choosing lightweight tools (SQLite, native ES modules, minreq) isn't a compromise—it eliminates build bottlenecks, lowers server hosting costs, and gives you full visibility into how HTTP, authentication, and compilation actually work.
Would you like to save this directly into your devpulse/ARCHITECTURE.md file, or explore a next-step project idea (such as bridging Rust directly into Python with PyO3, or building a real-time WebSockets project)?
