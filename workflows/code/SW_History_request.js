// SW_History, Code node "History request" (P4 history, built by medo). The only workflow that touches patient data.
// Input: {mode: "consent" | "record" | "delete", user_hash, doc_date?, tests?: [{test, value, unit, ref_low, ref_high,
//         status, value_std, unit_std}]}.  user_hash = SHA-256 of the Telegram id + secret (MAIN); never the raw id.
// Everything is whitelisted and typed here, then handed to the database as query PARAMETERS (never pasted into SQL).
const j = $input.first().json || {};
const mode = ['consent', 'record', 'delete'].includes(j.mode) ? j.mode : null;
const hash = typeof j.user_hash === 'string' ? j.user_hash.trim() : '';
const num = (v) => (v === null || v === undefined || v === '' ? null : Number.isFinite(Number(v)) ? Number(v) : null);
const text = (v, max = 40) => (typeof v === 'string' ? v.slice(0, max) : null);

let doc_date = typeof j.doc_date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(j.doc_date) && !Number.isNaN(Date.parse(j.doc_date))
  ? j.doc_date : new Date().toISOString().slice(0, 10);

const tests = (Array.isArray(j.tests) ? j.tests : [])
  .filter((t) => t && typeof t.test === 'string' && /^[a-z0-9_]{1,40}$/.test(t.test) && num(t.value) !== null)
  .slice(0, 100)
  .map((t) => ({ test: t.test, value: num(t.value), unit: text(t.unit), ref_low: num(t.ref_low), ref_high: num(t.ref_high),
    status: text(t.status, 20), value_std: num(t.value_std), unit_std: text(t.unit_std) }));

let reason = null;
if (!mode) reason = 'mode must be consent, record or delete';
else if (!/^[A-Za-z0-9_-]{6,128}$/.test(hash)) reason = 'user_hash missing or not a hash';
else if (mode === 'record' && !Array.isArray(j.tests)) reason = 'tests missing';

return [{ json: { mode, user_hash: hash, doc_date, tests_json: JSON.stringify(tests), test_keys: [...new Set(tests.map((t) => t.test))],
  _valid: reason === null, _reason: reason } }];
