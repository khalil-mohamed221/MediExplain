-- Migration 002 (medo, Person 1; for asma's SQL): History needs the result in the test's canonical unit, so a
-- trend can be shown across units (mg/dL now, mmol/L last time). value_std / unit_std are written by SW_Lab
-- (workflows/code/SW_Lab_rules.js: evaluateTest). Idempotent: safe to run on a database that already has them.
-- sql/init/ only runs on an EMPTY volume, so existing databases get this from scripts/dev/n8n_local_setup.py.
\connect mediexplain

ALTER TABLE lab_results ADD COLUMN IF NOT EXISTS value_std NUMERIC;
ALTER TABLE lab_results ADD COLUMN IF NOT EXISTS unit_std  TEXT;

-- "previous value of this test for this patient" and "delete everything of this patient"
CREATE INDEX IF NOT EXISTS idx_documents_user_date ON documents (user_hash, doc_date DESC, received_at DESC);
CREATE INDEX IF NOT EXISTS idx_lab_results_doc_test ON lab_results (document_id, test);
