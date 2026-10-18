// Tests for SW_Router (Person 1). Runs the Code node exactly as stored in workflows/SW_Router.json.
// Real Reader outputs (eval/extraction/runs/v2*) go through scripts/parse_reader_output.js first,
// the same as in n8n.
// Usage: node scripts/test_router.js
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');

const wf = JSON.parse(read('workflows/SW_Router.json'));
const routerCode = wf.nodes.find((n) => n.type === 'n8n-nodes-base.code').parameters.jsCode;
const router = (a) => new Function('$json', routerCode)(a)[0].json;
const parse = (raw) => new Function('$json', read('scripts/parse_reader_output.js'))({ text: raw })[0].json;

const A = JSON.parse(read('contracts/examples/router/input.json'));
const LAB = JSON.parse(read('contracts/examples/reader/expected_output_lab.json'));
const clone = (o) => JSON.parse(JSON.stringify(o));
const withDrug = (patch) => { const a = clone(A); Object.assign(a.drugs[0], patch); return a; };

const cases = [
  ['contract example (prescription)', A, 'prescription'],
  ['contract example (lab report)', LAB, 'lab_report'],
  ['Reader error', { error: 'invalid_json' }, 'reject'],
  ['doc_type other', { ...clone(A), doc_type_guess: 'other' }, 'reject'],
  ['legibility 0.3', { ...clone(A), legibility: 0.3 }, 'reject'],
  ['legibility missing', { ...clone(A), legibility: undefined }, 'reject'],
  ['nothing found', { ...clone(A), drugs: [] }, 'reject'],
  ['low confidence drug', withDrug({ name: 'Amoxicilin', confidence: 0.55 }), 'confirm', ['Amoxicilin?']],
  ['confidence missing', withDrug({ confidence: undefined }), 'confirm', ['Amoxicillin?']],
  ['confidence exactly 0.7', withDrug({ confidence: 0.7 }), 'prescription'],
  ['unreadable field', { ...clone(A), unreadable_fields: ['Amoxicillin.strength'] }, 'confirm', ['Amoxicillin.strength?']],
  ['says prescription, only tests', { ...clone(LAB), doc_type_guess: 'prescription' }, 'confirm'],
  ['lab row without value', (() => { const l = clone(LAB); l.tests[0].value = null; return l; })(), 'confirm'],
  ['drugs is not a list', { ...clone(A), drugs: null }, 'reject'],
];

// Real Reader runs from Person 2: clean ones must route through, blurred ones are allowed to stop at confirm.
for (const [dir, okRoutes] of [['v2', null], ['v2_blur', ['confirm']]]) {
  for (const f of fs.readdirSync(path.join(ROOT, 'eval/extraction/runs', dir))) {
    const a = parse(read(`eval/extraction/runs/${dir}/${f}`));
    const truth = f.startsWith('RX') ? 'prescription' : 'lab_report';
    cases.push([`real run ${dir}/${f}`, a, okRoutes ? [truth, ...okRoutes] : truth]);
  }
}

// Self-consistency (second_read): the blurred LAB-001 read misses critical potassium 6.8 -> 5.3
// with confidence 0.75. Paired with a second read that disagrees, it must stop at confirm.
const run = (p) => parse(read(`eval/extraction/runs/${p}`));
cases.push(
  ['2 reads agree (LAB-001)', { ...run('v2/LAB-001.json'), second_read: run('v2/LAB-001.json') }, 'lab_report'],
  ['2 reads disagree (LAB-001 blur)', { ...run('v2_blur/LAB-001_blur.json'), second_read: run('v2/LAB-001.json') }, 'confirm'],
  ['2 reads agree (RX-001)', { ...run('v2/RX-001.json'), second_read: run('v2/RX-001.json') }, 'prescription'],
  ['2nd read failed -> ignored', { ...run('v2/RX-001.json'), second_read: { error: 'invalid_json' } }, 'prescription'],
  ['2nd read missed a drug', { ...clone(A), second_read: { ...clone(A), drugs: [] } }, 'confirm', ['Amoxicillin?']],
);

let fail = 0;
for (const [name, input, want, wantAsk] of cases) {
  const r = router(input);
  const okRoute = Array.isArray(want) ? want.includes(r.route) : r.route === want;
  const okAsk = !wantAsk || JSON.stringify(r.ask_user) === JSON.stringify(wantAsk);
  const okShape = typeof r.reason === 'string' && Array.isArray(r.ask_user)
    && ['prescription', 'lab_report', 'confirm', 'reject'].includes(r.route);
  const ok = okRoute && okAsk && okShape;
  if (!ok) fail++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name.padEnd(36)} -> ${r.route.padEnd(12)} ${r.ask_user.length ? JSON.stringify(r.ask_user) : ''}  (${r.reason})`);
}
console.log(`\n${cases.length - fail}/${cases.length} passed`);
process.exit(fail ? 1 : 0);
