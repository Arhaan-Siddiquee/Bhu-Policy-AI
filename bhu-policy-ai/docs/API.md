# BhuPolicy AI — REST API Documentation

## Base URL
`/api` (Default local port: `http://localhost:8000`)

---

## Endpoints

### 1. Authentication (`/api/auth`)
- `POST /api/auth/register`: Create user account (`email`, `password`, `full_name`, `role`).
- `POST /api/auth/login`: Authenticate and receive HS256 JWT access token.
- `GET /api/auth/me`: Retrieve current researcher profile.
- `POST /api/auth/logout`: End user session.

### 2. Universal File Management (`/api/files`)
- `POST /api/files/upload`: Upload single document or dataset (multipart/form-data).
- `POST /api/files/upload-multiple`: Bulk file ingestion.
- `GET /api/files`: List user's files with pagination, search, and category filters.
- `GET /api/files/{id}`: Detailed file status and checksum metadata.
- `GET /api/files/{id}/preview`: Preview extracted text excerpts or sample table rows.
- `POST /api/files/{id}/retry`: Re-queue failed file ingestion job.
- `DELETE /api/files/{id}`: Delete file and associated chunks.

### 3. AI Research Assistant (`/api/research`)
- `POST /api/research/ask`: Core query endpoint. Accepts `question`, `file_ids`, `dataset_ids`, `workspace_id`, and `analysis_scope`. Returns answer, citations, calculation methodologies, tables, and charts.
- `GET /api/research/conversations`: List historical research threads.
- `GET /api/research/conversations/{id}`: Full message transcript.
- `GET /api/research/citations/{id}`: Inspect source document passage.

### 4. Structured Datasets (`/api/datasets`)
- `GET /api/datasets`: List imported tabular datasets.
- `GET /api/datasets/{id}/preview`: View first N rows and columns.
- `GET /api/datasets/{id}/profile`: Statistical summary (min, max, mean, nulls, distinct counts).
- `POST /api/datasets/{id}/analyse`: Execute deterministic query on dataset.
- `GET /api/datasets/{id}/export`: Download cleaned CSV.

### 5. GeoInsights GIS (`/api/geo`)
- `GET /api/geo/regions`: Administrative area hierarchy (country, state, district).
- `GET /api/geo/indicators`: List measurable policy indicators.
- `GET /api/geo/map`: GeoJSON FeatureCollection with attached indicator values and classification breaks.
- `GET /api/geo/regions/{id}/observations`: Historical observation series.
- `GET /api/geo/comparisons`: Comparative regional values.

### 6. Policy Simulator (`/api/scenarios`)
- `POST /api/scenarios`: Create simulation scenario and calculate period projections.
- `GET /api/scenarios`: List saved hypothetical scenarios.
- `GET /api/scenarios/{id}`: Inspect scenario formulas and multi-year projection tables.

