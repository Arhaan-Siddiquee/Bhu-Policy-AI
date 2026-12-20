# BhuPolicy AI

Open [BhuPolicy AI](https://bhu-policy-ai.vercel.app).

A land governance research prototype. Next.js exports the dashboard, FastAPI serves it alongside the API, and PostgreSQL stores originals, tables, vectors, geometry, chat and scenario history. The server uses a small CPU language model with constrained extractive generation. The optional Windows Ollama configuration uses Qwen3 for free-text answers. Neither mode requires a paid inference API.

## Run on Windows with Docker Desktop

1. Clone this repository and open PowerShell at its root. Copy .env.example to .env and set POSTGRES_PASSWORD to a new long random alphanumeric value.
2. Run `docker compose up --build -d`. The first build downloads pinned model weights, compiles llama.cpp and builds the dashboard.
3. Open http://localhost:8000 and register. Check /api/health and /api/docs. Stop with `docker compose down`. The named database volume retains originals and derived data. Keep it backed up.
4. Optional local Qwen mode: install Ollama on the host, run `ollama pull qwen3:4b`, set OLLAMA_BASE_URL=http://host.docker.internal:11434 in .env and rerun `docker compose up -d`. Check model_ready. The Docker host must be able to reach Ollama. Avoid public exposure of port 11434.

## First demonstration

- The shared research brief and CSV appear immediately. Ask “What is the main objective of SVAMITVA?” on the brief. Expand the numbered passage. Try an unrelated question to exercise abstention.
- In Data Imports ask “Top 5 by Cards distributed” or “Average Cards prepared”. Calculations support one named numeric column with count, sum, mean, median, top or bottom rankings and explicit first-label matches. Confirm the displayed method before relying on an answer.
- GeoInsights displays two percentages for 22 selected states on 4 August 2026. Each denominator is notified villages for that state. The simulator starts with the same observations. Save two runs on the same indicator and compare them by year.
- Upload non-sensitive sources only. Each account has 40 private files and 32 MiB of original storage, with 8 MiB per file, five per batch. PDF requires embedded text. DOCX, TXT, Markdown, CSV, XLSX, XLS and JSON are supported. GeoJSON and zipped DBF attributes become tables. Uploaded boundaries do not replace the curated map. Failed batches roll back. Deleting a private file removes its dependent turns.

## Deployment and evaluation

Build the root Dockerfile with an empty dedicated PostgreSQL database supporting pgvector and PostGIS. Set DATABASE_URL only in the host's secret environment. The application initializes the schema under a transaction lock, seeds shared data once, and listens on PORT. /api/live is a lightweight check. /api/health queries the database. Run one worker per small instance. The static frontend uses the same origin. For hot reload, run npm ci and npm run dev in frontend with the API on port 8000.

All registrations are researchers. Promote only a known registered account by UUID through the database console. Administrator access shows aggregate metrics only. No default account or password is shipped. Sessions expire after 24 hours. This is a teaching prototype without email verification, password reset, enterprise auditing or a legal accuracy guarantee.

## Sources and limitations

- [Ministry of Panchayati Raj, PIB release 2294294](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2294294), 4 August 2026. The text is a project-authored summary. The CSV transcribes selected state rows in Annexure I. This snapshot does not update automatically. Do not extrapolate subset totals to India.
- [Natural Earth Admin 1](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/), simplified public-domain thematic geometry. OpenStreetMap tiles require internet. Boundaries are illustrative.
- [MiniLM](https://huggingface.co/Xenova/all-MiniLM-L6-v2) and [SmolLM2](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF) are fetched and checked by backend/models.py. The extractive decoder can select a weak sentence. Relevance scores are ranking signals. Inspect source material before drawing conclusions.

### Tests

Use a disposable local PostgreSQL database with both extensions, Python 3.12 and a C++ build toolchain. From backend, install requirements plus llama-cpp-python==0.3.8 and pytest, set DATABASE_URL to that local database and run python models.py followed by python -m pytest -q. Leave OLLAMA_BASE_URL unset for the default inference tests. Tests create two random accounts, verify isolation and clean them up, leaving public seed data. From frontend run npm ci and npm run build for the production export.

### Hosted classroom deployment

The static frontend on Vercel proxies /api to the Render web service. Render runs FastAPI and the CPU models. DATABASE_URL is a Render secret for the dedicated Neon database. The Blueprint leaves that value under dashboard control. Never expose a database URL to the frontend. The app uses a dedicated read-write login with BHU_SCHEMA_MANAGED=true. In this mode the service expects populated tables and skips DDL and seeding on restart. Run schema upgrades separately with the database owner. Local Compose still initializes its own PostgreSQL instance.

For a new deployment provision a PostgreSQL database with vector and postgis. Initialize with an owner account using the Docker image and BHU_SCHEMA_MANAGED=false once. After initialization switch to a separate read-write account and set BHU_SCHEMA_MANAGED=true. Keep backups and monitor provider storage and compute quotas. Update the API rewrite in vercel.json for any new backend domain.

Use Account Settings → Export my research to download your own originals, metadata, workspaces, questions, answers and scenario history as a ZIP. It does not contain credentials or shared files. Keep this export private. It supports manual recovery of research materials, not one-click database restoration.
