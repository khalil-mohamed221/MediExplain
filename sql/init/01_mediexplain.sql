-- Owner: asma (Person 4), run together with medo (Person 1) - see OWNERS.md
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
  status      TEXT
);

CREATE TABLE prescription_items (
  id          SERIAL PRIMARY KEY,
  document_id INT REFERENCES documents ON DELETE CASCADE,
  generic     TEXT,
  strength    TEXT,
  dose        TEXT,
  frequency   TEXT,
  duration    TEXT
);
