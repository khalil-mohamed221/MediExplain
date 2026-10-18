// Offline checks of the code inside workflows/eval/EVAL_Retrieval.json (no model, no Qdrant):
//  - the name resolver finds, for each of the 40 queries, exactly the drug or test that queries.csv says is correct
//  - the search builder makes the 4 drug conditions / 2 lab conditions, filters only when a name was resolved
// Usage: node scripts/p6/test_eval_retrieval.js
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..', '..');
const wf = JSON.parse(fs.readFileSync(path.join(ROOT, 'workflows/eval/EVAL_Retrieval.json'), 'utf8'));
const code = (n) => wf.nodes.find((x) => x.name === n).parameters.jsCode;
const items = (a) => a.map((j) => ({ json: j }));
let fail = 0;
const check = (name, ok, d = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${ok || !d ? '' : '  ' + d}`); };

const queries = new Function(code('Queries'))().map((i) => i.json);
check('40 queries with ids Q01..Q40', queries.length === 40 && queries[0].qid === 'Q01' && queries[39].qid === 'Q40');

const resolved = new Function('$input', code('Resolve names'))({ all: () => items(queries) }).map((i) => i.json);
const wrong = resolved.filter((q) => (q.resolved || '') !== (q.correct_drug_or_test || ''));
check('resolver: every query resolves to the drug / test of queries.csv (brands too, out_of_corpus -> nothing)', wrong.length === 0,
  JSON.stringify(wrong.map((q) => [q.query, q.resolved, q.correct_drug_or_test])));
check('resolver: "Glucophage" -> metformin hydrochloride, "Lipitor" -> atorvastatin calcium',
  resolved.find((q) => /Glucophage/.test(q.query)).resolved === 'metformin hydrochloride' && resolved.find((q) => /Lipitor/.test(q.query)).resolved === 'atorvastatin calcium');

const emb = { embeddings: resolved.map(() => ({ values: [0.1, 0.2] })) };
const searches = new Function('$input', '$', code('Build searches'))({ first: () => ({ json: emb }) }, () => ({ all: () => items(resolved) })).map((i) => i.json);
const nDrug = resolved.filter((q) => q.type !== 'lab').length, nLab = resolved.filter((q) => q.type === 'lab').length;
check('searches: 4 conditions per drug query, 2 per lab query', searches.length === nDrug * 4 + nLab * 2, `${searches.length}`);
check('searches: A -> drugs_fixed, B -> drugs_sections, lab -> lab_guides', searches.filter((s) => s.condition.startsWith('A')).every((s) => s.collection === 'drugs_fixed')
  && searches.filter((s) => s.condition.startsWith('B')).every((s) => s.collection === 'drugs_sections') && searches.filter((s) => s.condition.startsWith('lab')).every((s) => s.collection === 'lab_guides'));
check('searches: raw conditions have no filter; filtered ones filter on the resolved name only when there is one',
  searches.filter((s) => /raw/.test(s.condition)).every((s) => !s.body.filter)
  && searches.filter((s) => /filtered/.test(s.condition)).every((s) => (s.resolved ? s.body.filter.must[0].match.value === s.resolved : !s.body.filter)));
check('searches: lab filter key is metadata.test_name, drug filter key is metadata.drug_generic',
  searches.filter((s) => s.condition === 'lab filtered').every((s) => s.body.filter.must[0].key === 'metadata.test_name')
  && searches.filter((s) => s.condition === 'B filtered' && s.resolved).every((s) => s.body.filter.must[0].key === 'metadata.drug_generic'));
check('the 3 out_of_corpus queries get only raw searches', searches.filter((s) => s.type === 'out_of_corpus').every((s) => !s.filtered) && searches.filter((s) => s.type === 'out_of_corpus').length === 12);
console.log(fail ? `\n${fail} FAILED` : '\nall passed');
process.exit(fail ? 1 : 0);
