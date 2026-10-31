# BhuPolicy AI — Database Schema Reference

## 1. Relational & Spatial Infrastructure
The database is built on **PostgreSQL 16**, enriched with:
- `uuid-ossp`: Native UUID primary keys
- `postgis`: Geographic objects and spatial indexing
- `vector`: High-dimensional vector storage and cosine similarity search (`pgvector`)
- `pg_trgm`: Trigram indexing for fuzzy text matching

---

## 2. Entity Relationship Overview

```mermaid
erDiagram
    users ||--o{ file_uploads : owns
    users ||--o{ research_workspaces : creates
    users ||--o{ conversations : initiates
    users ||--o{ policy_scenarios : creates
    users ||--o{ datasets : uploads
    users ||--o{ audit_logs : generates

    file_uploads ||--o| documents : extracted_to
    file_uploads ||--o| datasets : profiles_to
    file_uploads }o--o| research_workspaces : assigned_to

    documents ||--|{ document_chunks : contains
    document_chunks ||--o| document_embeddings : has_vector

    datasets ||--|{ dataset_columns : defines
    datasets ||--|{ dataset_rows : stores

    conversations ||--|{ messages : contains
    messages ||--o{ answer_citations : cites

    administrative_areas ||--o{ indicator_observations : located_at
    indicators ||--o{ indicator_observations : measures
    indicators ||--o{ policy_scenarios : targets
```

---

## 3. Data Tables & Column Details

### `users`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK, default `uuid_generate_v4()` | Unique user identifier |
| `email` | VARCHAR(320) | UNIQUE, NOT NULL | Official login email |
| `full_name` | VARCHAR(256) | NOT NULL | User's full name |
| `hashed_password` | VARCHAR(512) | NOT NULL | Bcrypt password hash |
| `role` | ENUM | NOT NULL | `admin`, `researcher`, `analyst`, `readonly` |
| `is_active` | BOOLEAN | DEFAULT TRUE | Account active flag |
| `created_at` | TIMESTAMPTZ | NOT NULL | Creation timestamp |

### `file_uploads`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | UUID | PK | File upload identifier |
| `user_id` | UUID | FK -> `users.id` | Ownership reference |
| `filename` | VARCHAR(512) | NOT NULL | Unique storage filename |
| `original_filename` | VARCHAR(512) | NOT NULL | Uploaded filename |
| `file_type` | VARCHAR(50) | NOT NULL | Extension (e.g., `pdf`, `csv`, `xlsx`) |
| `file_size` | INTEGER | NOT NULL | Size in bytes |
| `checksum_sha256` | VARCHAR(64) | NULLABLE | SHA256 integrity hash |
| `status` | ENUM | NOT NULL | Processing state |

### `document_chunks` & `document_embeddings`
- `document_chunks` preserves `content`, `page_number`, `section_heading`, and `token_count`.
- `document_embeddings` holds `embedding vector(768)` indexing document representations through `pgvector`.

### `administrative_areas` & `indicator_observations`
- `administrative_areas`: administrative boundaries with `geometry_geojson`, `level` (`country`, `state`, `district`), and centroid coordinates.
- `indicator_observations`: measurable values attached to `indicator_id` and `area_id` with `reporting_period`, `source`, and `validation_status`.

