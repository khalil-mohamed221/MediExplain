// SW_Lab, Code node "Split tests" (P4, built by medo): input {tests: [contract A tests], user_hash, doc_date, sex?}
// -> one item per test, which is what P4's rules node ("Lab rules") reads. No tests at all -> a marker item.
const j = $input.first().json || {};
const tests = (Array.isArray(j.tests) ? j.tests : []).filter((t) => t && typeof t === 'object' && !Array.isArray(t));
if (!tests.length) return [{ json: { no_tests: true } }];
const sex = j.sex === 'male' || j.sex === 'female' ? { sex: j.sex } : {};
return tests.map((t) => ({ json: { ...t, ...sex } }));
