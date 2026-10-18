-- Owner: asma (Person 4), run together with medo (Person 1) - see README.md
-- Runs once on first start of the Postgres container (empty volume).
-- Creates the application database and the 4 tables from the master plan / Person 4's file.
CREATE DATABASE mediexplain;
\connect mediexplain

CREATE TABLE users (
  user_hash  TEXT PRIMARY KEY,
  consent    BOOLEAN DEFAULT false,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE documents (
  id          SERIAL PRIMARY KEY,
  user_hash   TEXT REFERENCES users ON DELETE CASCADE,
  doc_type    TEXT,
  doc_date    DATE,
  received_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE lab_results (
  id          SERIAL PRIMARY KEY,
  document_id INT REFERENCES documents ON DELETE CASCADE,
  test        TEXT,
  value       NUMERIC,
  unit        TEXT,
  ref_low     NUMERIC,
  ref_high    NUMERIC,
  status      TEXT,
  value_std   NUMERIC,   -- added by medo: the value in the test's canonical unit (data/lab_tests.csv), for trends
  unit_std    TEXT       --   across units; see sql/migrations/002_lab_results_std.sql
);

CREATE INDEX idx_documents_user_date ON documents (user_hash, doc_date DESC, received_at DESC);
CREATE INDEX idx_lab_results_doc_test ON lab_results (document_id, test);

CREATE TABLE prescription_items (
  id          SERIAL PRIMARY KEY,
  document_id INT REFERENCES documents ON DELETE CASCADE,
  generic     TEXT,
  strength    TEXT,
  dose        TEXT,
  frequency   TEXT,
  duration    TEXT
);

-- Added by medo (Person 1): failures of MAIN / the workflows, one short line each, no patient data
-- (same table as sql/migrations/003_error_log.sql).
CREATE TABLE error_log (
  id           SERIAL PRIMARY KEY,
  occurred_at  TIMESTAMPTZ DEFAULT now(),
  workflow     TEXT,
  node         TEXT,
  message      TEXT,
  execution_id TEXT
);
CREATE INDEX idx_error_log_time ON error_log (occurred_at DESC);
