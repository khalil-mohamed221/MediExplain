// SW_Lab, Code node "History payload": what SW_History needs - every result with a test key and a number, in the
// canonical unit too (value_std) so a trend works across units. No user_hash (no consent / no Telegram id, e.g. a
// test run) -> nothing is stored and nothing is looked up.
const start = $('When Executed by Another Workflow').first().json || {};
const rows = $('Lab rules').all().map((i) => i.json).filter((r) => r && r.test && typeof r.value === 'number');
const expl = $input.first().json || {};
const hash = typeof start.user_hash === 'string' ? start.user_hash.trim() : '';
return [{ json: {
  mode: 'record', user_hash: hash, doc_date: start.doc_date || null,
  tests: rows.map((r) => ({ test: r.test, value: r.value, unit: r.unit, ref_low: r.ref_low, ref_high: r.ref_high,
    status: r.status, value_std: r.value_std, unit_std: r.unit_std })),
  explanations: expl.explanations || {}, agent_failed: expl.agent_failed || [], _store: hash !== '' && rows.length > 0 } }];
