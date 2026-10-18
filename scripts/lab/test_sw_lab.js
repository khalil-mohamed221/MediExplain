// Tests for the code parts of SW_Lab and SW_History (Person 4's pieces, built by medo): runs the Code nodes exactly
// as stored in workflows/SW_Lab.json and workflows/SW_History.json. The agent, the database and the sub-workflow call
// are simulated (they are exercised for real in n8n: `python eval/lab/run_lab_eval.py`, TEST - History).
// Usage: node scripts/lab/test_sw_lab.js
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..', '..');
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');
const json = (p) => JSON.parse(read(p));
const LAB = json('workflows/SW_Lab.json');
const HIST = json('workflows/SW_History.json');
const src = (wf, name) => wf.nodes.find((n) => n.name === name).parameters.jsCode;
const items = (arr) => arr.map((j) => ({ json: j }));

// Run Code node `name` of `wf`. input = items it receives; refs = {nodeName: [json, ...]} for $('Node').
function run(wf, name, input, refs = {}) {
  const $ = (n) => { if (!(n in refs)) throw new Error(`node ${n} not provided`); return { first: () => ({ json: refs[n][0] }), all: () => items(refs[n]) }; };
  const $input = { first: () => items(input)[0], all: () => items(input) };
  return new Function('$input', '$', src(wf, name))($input, $).map((i) => i.json);
}
const lab = (name, input, refs) => run(LAB, name, input, refs);
const hist = (name, input, refs) => run(HIST, name, input, refs);

let fail = 0;
const check = (name, ok, detail = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${ok || !detail ? '' : '  ' + detail}`); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

const LAB1 = json('test_set/ground_truth/LAB-001.json');
const rules = (tests, extra = {}) => lab('Lab rules', tests.map((t) => ({ ...t, ...extra })));
const R1 = rules(LAB1.tests);

// ---- 1. Split tests ----
check('split: no tests -> marker', eq(lab('Split tests', [{ tests: [] }]), [{ no_tests: true }]) && eq(lab('Split tests', [{}]), [{ no_tests: true }]));
check('split: one item per test, junk removed, sex only male/female',
  (() => { const o = lab('Split tests', [{ tests: [{ name: 'K', value: 1 }, null, 'x', [1]], sex: 'male' }]); return o.length === 1 && o[0].sex === 'male'; })()
  && !('sex' in lab('Split tests', [{ tests: [{ name: 'K' }], sex: 'robot' }])[0]));

// ---- 2. P4's rules inside the workflow are byte for byte the merged file ----
check('Lab rules node == workflows/code/SW_Lab_rules.js (unchanged)', src(LAB, 'Lab rules') === read('workflows/code/SW_Lab_rules.js').replace(/\r\n/g, '\n'));   // git stores LF
check('every printed name of LAB-001 is recognised (incl. "Glucose, fasting")', R1.every((r) => r.test), JSON.stringify(R1.filter((r) => !r.test).map((r) => r.name_on_doc)));
check('"Glucose, Fasting" (p6 wording) and "Glucose (fasting)" recognised', rules([{ name: 'Glucose, Fasting', value: 100, unit: 'mg/dL' }, { name: 'Glucose (fasting)', value: 100, unit: 'mg/dL' }]).every((r) => r.test === 'glucose'));
check('LAB-001: potassium critical_high, glucose high, sodium normal', R1.find((r) => r.test === 'potassium').status === 'critical_high'
  && R1.find((r) => r.test === 'glucose').status === 'high' && R1.find((r) => r.test === 'sodium').status === 'normal');

// ---- 3. Pick abnormal ----
const picked = lab('Pick abnormal', R1.map((r) => r));
check('pick: the 6 abnormal results of LAB-001, direction in words', eq(picked.map((p) => p.test), ['potassium', 'creatinine', 'glucose', 'hba1c', 'alt', 'total_cholesterol'])
  && picked[0].direction === 'very high' && picked[1].direction === 'high');
check('pick: nothing abnormal -> marker', eq(lab('Pick abnormal', rules([{ name: 'Sodium', value: 140, unit: 'mmol/L', ref_low: 135, ref_high: 145 }])), [{ none: true }]));
check('pick: unknown test name is not sent to the agent (no test key)', eq(lab('Pick abnormal', rules([{ name: 'Ketones', value: 5, unit: 'mg/dL', ref_low: 0, ref_high: 1 }])), [{ none: true }]));
check('pick: duplicate test sent once, critical low direction', (() => {
  const o = lab('Pick abnormal', rules([{ name: 'Potassium', value: 2.4, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 }, { name: 'K', value: 2.5, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 }]));
  return o.length === 1 && o[0].direction === 'very low';
})());

// ---- 4. Collect explanations (the agent is simulated) ----
const P = [{ test: 'potassium' }, { test: 'alt' }, { test: 'hba1c' }, { test: 'creatinine' }];
const ans = (explanation, found = true) => ({ output: { found, explanation } });
const coll = lab('Collect explanations', [
  ans('Potassium is a mineral. A high level can be linked to some medicines. Normal is 3.5 to 5.1. Ask your doctor.'),
  { error: 'quota' },
  ans('', true),
  ans('One. Two. Three. Four. Five.'),
], { 'Pick abnormal': P })[0];
check('collect: sentences with a digit dropped, others kept', coll.explanations.potassium === 'Potassium is a mineral. A high level can be linked to some medicines. Ask your doctor.');
check('collect: failed agent / empty answer -> no explanation, listed', eq(coll.agent_failed, ['alt', 'hba1c']) && !('alt' in coll.explanations));
check('collect: at most 3 sentences', coll.explanations.creatinine === 'One. Two. Three.');
check('collect: found=false -> none', eq(lab('Collect explanations', [ans('Something.', false)], { 'Pick abnormal': [{ test: 'tsh' }] })[0].explanations, {}));
check('collect: a digit-only answer leaves nothing', eq(lab('Collect explanations', [ans('Between 4 and 5.')], { 'Pick abnormal': [{ test: 'tsh' }] })[0].agent_failed, ['tsh']));

// ---- 5. History payload ----
const start = { tests: LAB1.tests, user_hash: 'abcdef1234', doc_date: '2026-10-18' };
const hp = (s) => lab('History payload', [{ explanations: { potassium: 'x' }, agent_failed: [] }], { 'When Executed by Another Workflow': [s], 'Lab rules': R1 })[0];
const p1 = hp(start);
check('payload: every result with a test key and a number, with value_std', p1.tests.length === 11 && p1.tests.every((t) => typeof t.value_std === 'number' && t.unit_std)
  && p1._store === true && p1.mode === 'record' && p1.doc_date === '2026-10-18');
check('payload: no user_hash -> nothing stored', hp({ tests: LAB1.tests })._store === false && hp({ ...start, user_hash: '   ' })._store === false);
check('payload: unknown tests are not stored', lab('History payload', [{}], { 'When Executed by Another Workflow': [start],
  'Lab rules': rules([{ name: 'Ketones', value: 5, unit: 'mg/dL' }, { name: 'K', value: 4, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 }]) })[0].tests.length === 1);

// ---- 6. Contract C ----
const cc = (rows, explanations = {}, previous = {}, histItem) => lab('Contract C', [histItem || { mode: 'record', saved: true, previous }],
  { 'History payload': [{ explanations }], 'Lab rules': rows })[0];
const ex = json('contracts/examples/lab/input.json');
const exRows = rules(ex.tests);
const out = cc(exRows, { potassium: 'Potassium helps nerves and muscles, including the heart, work. A high level can be linked to several causes.' },
  { potassium: { value_std: 4.6, unit_std: 'mmol/L', date: '2026-08-12' } });
check('contract C == the contract example (explanation + trend)', eq(out, json('contracts/examples/lab/expected_output.json')), JSON.stringify(out));
check('contract C: only contract fields', out.tests.every((t) => eq(Object.keys(t), ['name_on_doc', 'test', 'value', 'unit', 'ref_low', 'ref_high', 'range_source', 'status', 'explanation', 'previous'])));
const gl = (unit, value, lo, hi) => rules([{ name: 'Glucose', value, unit, ref_low: lo, ref_high: hi }]);
const prevGl = { glucose: { value_std: 90.09, unit_std: 'mg/dL', date: '2026-08-12' } };
check('trend across units: stored mg/dL shown in the mmol/L printed today', (() => { const t = cc(gl('mmol/L', 11.2, 3.9, 5.6), {}, prevGl).tests[0].previous; return t && t.unit === 'mmol/L' && Math.abs(t.value - 5.0) < 0.05 && t.date === '2026-08-12'; })());
check('trend same unit: shown as stored', cc(gl('mg/dL', 126, 70, 99), {}, prevGl).tests[0].previous.value === 90.09);
check('trend: unit that cannot be converted -> no trend (never compare different units)', cc(gl('furlongs', 126, 70, 99), {}, prevGl).tests[0].previous === null);
check('trend: nothing stored -> null; SW_History failed -> still returns today\'s result', cc(gl('mg/dL', 126, 70, 99), {}, {}).tests[0].previous === null
  && cc(gl('mg/dL', 126, 70, 99), {}, {}, { error: 'boom' }).tests[0].status === 'high');
check('explanation only for abnormal results', (() => { const o = cc(rules([{ name: 'Sodium', value: 140, unit: 'mmol/L', ref_low: 135, ref_high: 145 }, { name: 'K', value: 6.8, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 }]),
  { sodium: 'should not appear', potassium: 'ok' }); return o.tests[0].explanation === '' && o.tests[1].explanation === 'ok' && o.has_critical === true; })());
check('no tests -> empty contract C', eq(lab('Empty contract C', [{}]), [{ tests: [], has_critical: false }]));

// ---- 7. SW_History: request validation (the only workflow that touches patient data) ----
const rq = (j) => hist('History request', [j])[0];
const t1 = { test: 'potassium', value: 6.8, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1, status: 'critical_high', value_std: 6.8, unit_std: 'mmol/L' };
check('request: valid record', (() => { const r = rq({ mode: 'record', user_hash: 'abcdef1234', doc_date: '2026-10-18', tests: [t1] }); return r._valid && r.doc_date === '2026-10-18' && eq(r.test_keys, ['potassium']) && JSON.parse(r.tests_json)[0].value === 6.8; })());
check('request: bad mode / missing or malicious hash rejected', ['wipe', undefined].every((m) => !rq({ mode: m, user_hash: 'abcdef1234' })._valid)
  && !rq({ mode: 'consent', user_hash: '' })._valid && !rq({ mode: 'consent', user_hash: "x'; DROP TABLE users;--" })._valid && !rq({ mode: 'consent', user_hash: 'abc' })._valid
  && !rq({ mode: 'consent', user_hash: 12345678901 })._valid);
check('request: record without tests rejected, consent/delete need none', !rq({ mode: 'record', user_hash: 'abcdef1234' })._valid && rq({ mode: 'delete', user_hash: 'abcdef1234' })._valid);
check('request: invalid date -> today', /^\d{4}-\d{2}-\d{2}$/.test(rq({ mode: 'record', user_hash: 'abcdef1234', tests: [], doc_date: '2026-13-45' }).doc_date)
  && rq({ mode: 'record', user_hash: 'abcdef1234', tests: [], doc_date: 'yesterday' }).doc_date !== 'yesterday');
check('request: tests whitelisted and typed (junk fields, bad keys, non-numbers dropped; "6,8" is not a number)', (() => {
  const r = rq({ mode: 'record', user_hash: 'abcdef1234', tests: [{ ...t1, evil: 'DROP', value: '6.8' }, { ...t1, test: "k'; --" }, { ...t1, value: 'high' }, { ...t1, value: null }, null, { ...t1, test: 'sodium', value: '140' }] });
  const t = JSON.parse(r.tests_json); return t.length === 2 && !('evil' in t[0]) && t[0].value === 6.8 && eq(r.test_keys, ['potassium', 'sodium']); })());
check('request: at most 100 results', JSON.parse(rq({ mode: 'record', user_hash: 'abcdef1234', tests: Array(150).fill(t1) }).tests_json).length === 100);
check('bad request answer: clean error, nothing saved', (() => { const o = hist('Bad request', [rq({ mode: 'x' })])[0]; return o.error === 'bad_request' && o.saved === false && eq(o.previous, {}); })());

// ---- 8. SW_History: answers ----
check('previous: one item, numbers typed, rows without value_std ignored', (() => {
  const o = hist('Collect previous', [{ test: 'potassium', value_std: '4.6', unit_std: 'mmol/L', doc_date: '2026-08-12' }, { test: 'alt', value_std: null }, {}])[0].previous;
  return eq(o, { potassium: { value_std: 4.6, unit_std: 'mmol/L', date: '2026-08-12' } }); })());
check('previous: empty lookup -> {}', eq(hist('Collect previous', [{}])[0].previous, {}));
check('record result: saved / not saved (no consent)', (() => {
  const refs = { 'Collect previous': [{ previous: { alt: { value_std: 1 } } }] };
  const a = hist('Record result', [{ document_id: 7, rows_saved: 3 }], refs)[0], b = hist('Record result', [{ document_id: null, rows_saved: 0 }], refs)[0];
  return a.saved === true && a.document_id === 7 && a.rows_saved === 3 && b.saved === false && b.document_id === null && a.mode === 'record'; })());
check('consent / delete results', hist('Consent result', [{ user_hash: 'x' }])[0].ok === true && hist('Consent result', [{}])[0].ok === false
  && eq(hist('Delete result', [{ deleted_documents: 2, deleted_user: 1 }])[0], { mode: 'delete', deleted_user: true, deleted_documents: 2 })
  && hist('Delete result', [{ deleted_documents: 0, deleted_user: 0 }])[0].deleted_user === false);

// ---- 9. SQL is parameterised: no value is ever pasted into a query ----
const sqlNodes = [...HIST.nodes, ...LAB.nodes].filter((n) => n.type === 'n8n-nodes-base.postgres');
check('every Postgres query uses $1.. parameters, no {{ }} inside the SQL', sqlNodes.length === 4 && sqlNodes.every((n) => /\$1/.test(n.parameters.query) && !/\{\{|\+|'\s*\$/.test(n.parameters.query)
  && /queryReplacement/.test(JSON.stringify(n.parameters.options))));

// ---- 10. ING - Lab guides: corpus, batching, points (embeddings faked) ----
const ING = json('workflows/ING_Lab_guides.json');
const corpus = run(ING, 'Corpus', [{}]);
const rows = read('data/corpus/lab_guides.jsonl').trim().split('\n').map((l) => JSON.parse(l));
check('ING corpus node == data/corpus/lab_guides.jsonl (171 records, text unchanged)', corpus.length === 171 && rows.length === 171
  && corpus.every((c, i) => c.text === rows[i].text && c.metadata.test_name === rows[i].test_name && c.metadata.section === rows[i].section));
check('ING point ids are unique uuids, same as scripts/lab/load_lab_guides.py', (() => {
  const py = require('child_process').spawnSync('python', ['-c',
    "import json,uuid,sys\nfor l in open('data/corpus/lab_guides.jsonl',encoding='utf-8'):\n r=json.loads(l)\n print(uuid.uuid5(uuid.NAMESPACE_URL,'mediexplain/lab_guides/'+r['test_name']+'|'+r['section']))"],
    { cwd: ROOT, encoding: 'utf8' }).stdout.trim().split(/\r?\n/);
  return new Set(corpus.map((c) => c.id)).size === 171 && eq(py, corpus.map((c) => c.id)); })());
const batch = run(ING, 'Batch request', corpus.slice(0, 40))[0];
check('ING batch: one request of 40 texts for the embedding model', batch.records.length === 40 && batch.request.requests.length === 40
  && batch.request.requests[0].model === 'models/gemini-embedding-001' && batch.request.requests[7].content.parts[0].text === corpus[7].text);
const fakeEmb = (n) => ({ embeddings: Array.from({ length: n }, (_, i) => ({ values: [i, 0.5, -0.5] })) });
const pts = run(ING, 'Build points', [fakeEmb(40)], { 'Batch request': [batch] })[0].points;
check('ING build points: id + vector + payload {content, metadata} (the layout the Lab agent reads)', pts.length === 40 && pts[3].id === corpus[3].id
  && eq(pts[3].vector, [3, 0.5, -0.5]) && pts[3].payload.content === corpus[3].text && pts[3].payload.metadata.test_name === corpus[3].metadata.test_name);
check('ING build points: wrong embedding count stops the run (never writes misaligned vectors)', (() => { try { run(ING, 'Build points', [fakeEmb(39)], { 'Batch request': [batch] }); return false; } catch (e) { return /mismatch/.test(e.message); } })());
check('ING collect: ok only when Qdrant holds exactly 171', run(ING, 'Collect', [{ result: { count: 171 } }])[0].ok === true && run(ING, 'Collect', [{ result: { count: 170 } }])[0].ok === false);

console.log(fail ? `${fail} FAILED` : 'all passed');
process.exitCode = fail ? 1 : 0;
