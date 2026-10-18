// n8n Code node — place directly after the Google Gemini node in SW_Reader.
// Cleans the model's text output, parses it, and checks the shape of contract A.
// On failure it returns {error:...} so MAIN can retry the Reader once and then
// fall back to "please resend a clearer photo".
//
// NOTE: check the real path of the text in YOUR node's output first (open an
// execution and look at the JSON). It changes between node versions.

const raw =
  $json.content?.parts?.[0]?.text ??
  $json.candidates?.[0]?.content?.parts?.[0]?.text ??
  $json.text ??
  $json.response ??
  '';

if (!raw) {
  return [{ json: { error: 'empty_model_output', raw: JSON.stringify($json).slice(0, 500) } }];
}

// Strip markdown fences and any prose around the object.
// Raw newlines/tabs become spaces: Gemini copies wrapped table cells ("Glucose,\nfasting")
// as literal line breaks inside strings, which JSON.parse rejects.
let clean = String(raw).replace(/```(?:json)?/gi, '').replace(/[\r\n\t]+/g, ' ').trim();
const first = clean.indexOf('{');
const last = clean.lastIndexOf('}');
if (first !== -1 && last !== -1 && last > first) {
  clean = clean.slice(first, last + 1);
}

let data;
try {
  data = JSON.parse(clean);
} catch (e) {
  return [{ json: { error: 'invalid_json', message: e.message, raw: clean.slice(0, 1000) } }];
}

// --- shape checks (cheap validation, no library needed) -------------------
const problems = [];
const TYPES = ['prescription', 'lab_report', 'other'];

if (!TYPES.includes(data.doc_type_guess)) problems.push('doc_type_guess');
if (typeof data.legibility !== 'number') problems.push('legibility');
if (!Array.isArray(data.drugs)) problems.push('drugs');
if (!Array.isArray(data.tests)) problems.push('tests');
if (!Array.isArray(data.unreadable_fields)) data.unreadable_fields = [];

if (problems.length) {
  return [{ json: { error: 'schema_mismatch', fields: problems, data } }];
}

// --- normalise ------------------------------------------------------------
// Guarantee every optional key exists, so downstream nodes never read undefined.
const num = (v) => (typeof v === 'number' && isFinite(v) ? v : null);
const str = (v) => (typeof v === 'string' && v.trim() !== '' ? v.trim() : null);

data.drugs = data.drugs.map((d) => ({
  name: str(d.name),
  strength: str(d.strength),
  dose: str(d.dose),
  frequency: str(d.frequency),
  duration: str(d.duration),
  confidence: num(d.confidence) ?? 0,
}));

data.tests = data.tests.map((t) => ({
  name: str(t.name),
  value: num(t.value),
  unit: str(t.unit),
  ref_low: num(t.ref_low),
  ref_high: num(t.ref_high),
  printed_flag: str(t.printed_flag),
  confidence: num(t.confidence) ?? 0,
}));

// Convenience fields the Router's confidence rule uses.
const all = [...data.drugs, ...data.tests];
data.item_count = all.length;
data.min_confidence = all.length ? Math.min(...all.map((i) => i.confidence)) : 0;
data.avg_confidence = all.length
  ? all.reduce((s, i) => s + i.confidence, 0) / all.length
  : 0;

return [{ json: data }];
