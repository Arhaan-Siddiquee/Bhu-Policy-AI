CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE IF NOT EXISTS accounts(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), email text UNIQUE NOT NULL, full_name text NOT NULL,
 password_hash text NOT NULL, role text DEFAULT 'researcher' CHECK(role IN ('admin','researcher','analyst')),
 is_active boolean DEFAULT true, created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS sessions(
 digest text PRIMARY KEY, owner_id uuid REFERENCES accounts ON DELETE CASCADE, expires timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS workspaces(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid NOT NULL REFERENCES accounts ON DELETE CASCADE,
 name text NOT NULL, description text DEFAULT '', is_default boolean DEFAULT false, created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS files(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid REFERENCES accounts ON DELETE CASCADE,
 workspace_id uuid REFERENCES workspaces ON DELETE SET NULL, filename text NOT NULL,
 title text NOT NULL, category text NOT NULL, description text, source_url text, file_type text NOT NULL,
 raw bytea NOT NULL, body text, pages int, created_at timestamptz DEFAULT clock_timestamp(),
 UNIQUE(owner_id,filename,title)
);
CREATE INDEX IF NOT EXISTS files_owner ON files(owner_id);
CREATE TABLE IF NOT EXISTS passages(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), file_id uuid NOT NULL REFERENCES files ON DELETE CASCADE,
 page int, content text NOT NULL, embedding vector(384) NOT NULL,
 search tsvector GENERATED ALWAYS AS (to_tsvector('english',content)) STORED
);
CREATE INDEX IF NOT EXISTS passage_file ON passages(file_id);
CREATE INDEX IF NOT EXISTS passage_fts ON passages USING gin(search);
CREATE TABLE IF NOT EXISTS datasets(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), file_id uuid NOT NULL REFERENCES files ON DELETE CASCADE,
 name text NOT NULL, sheet_name text, columns_json jsonb NOT NULL, records jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS datasets_file ON datasets(file_id);
CREATE TABLE IF NOT EXISTS regions(
 code text PRIMARY KEY, name text UNIQUE NOT NULL, geom geometry(Geometry,4326) NOT NULL CHECK(ST_IsValid(geom))
);
CREATE TABLE IF NOT EXISTS observations(
 region text REFERENCES regions, indicator text, period text, value float NOT NULL,
 PRIMARY KEY(region,indicator,period)
);
CREATE TABLE IF NOT EXISTS scenarios(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid NOT NULL REFERENCES accounts ON DELETE CASCADE,
 payload jsonb NOT NULL, created_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS conversations(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid NOT NULL REFERENCES accounts ON DELETE CASCADE,
 title text NOT NULL, created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now()
);
CREATE TABLE IF NOT EXISTS turns(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), conversation_id uuid REFERENCES conversations ON DELETE CASCADE,
 question text NOT NULL, result jsonb NOT NULL, file_ids uuid[] NOT NULL, created_at timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS thread_index ON turns(conversation_id);
