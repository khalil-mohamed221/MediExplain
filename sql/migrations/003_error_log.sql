-- 003: error_log, written by ERR - Error handler and by MAIN's error branch (Person 1).
-- One short line per failure: which workflow, which node, a clipped message, the n8n execution id. No patient data on purpose
-- (no chat id, no hash, no document text; the message is cut to 300 characters). Idempotent.
\connect mediexplain
CREATE TABLE IF NOT EXISTS error_log (
  id           SERIAL PRIMARY KEY,
  occurred_at  TIMESTAMPTZ DEFAULT now(),
  workflow     TEXT,
  node         TEXT,
  message      TEXT,
  execution_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_error_log_time ON error_log (occurred_at DESC);
