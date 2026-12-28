#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
REVOKE ALL ON DATABASE istea FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE SCHEMA archive;
CREATE SCHEMA published;
REVOKE ALL ON SCHEMA archive FROM PUBLIC;
REVOKE ALL ON SCHEMA published FROM PUBLIC;
DO $$ BEGIN
  EXECUTE format('CREATE ROLE istea_reader LOGIN PASSWORD %L CONNECTION LIMIT 12',
    btrim(pg_read_file('/run/secrets/reader_password'), chr(32)||chr(9)||chr(13)||chr(10)));
END $$;
GRANT CONNECT ON DATABASE istea TO istea_reader;
GRANT USAGE ON SCHEMA published TO istea_reader;
CREATE TABLE archive.snapshots (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  captured_at timestamptz NOT NULL DEFAULT now(),
  sha256 text NOT NULL UNIQUE,
  document jsonb NOT NULL
);
CREATE TABLE published.dashboard (
  id integer PRIMARY KEY CHECK (id=1),
  updated_at timestamptz NOT NULL DEFAULT now(),
  document jsonb NOT NULL
);
GRANT SELECT ON published.dashboard TO istea_reader;
CREATE TABLE published.surveys (
  id integer PRIMARY KEY CHECK (id=1),
  updated_at timestamptz NOT NULL DEFAULT now(),
  document jsonb NOT NULL
);
GRANT SELECT ON published.surveys TO istea_reader;
ALTER ROLE istea_reader SET default_transaction_read_only = on;
ALTER ROLE istea_reader SET statement_timeout = '3s';
SQL
