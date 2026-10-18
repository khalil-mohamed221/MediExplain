// SW_History, Code node "Collect previous": the lookup returns one row per test (or none: the node is set to
// always output an item). Make it ONE item {previous: {test: {value_std, unit_std, date}}}, so "Save results"
// runs once.
const previous = {};
for (const item of $input.all()) {
  const r = item.json || {};
  if (r.test && r.value_std !== null && r.value_std !== undefined && Number.isFinite(Number(r.value_std))) {
    previous[r.test] = { value_std: Number(r.value_std), unit_std: r.unit_std || null, date: r.doc_date || null };
  }
}
return [{ json: { previous } }];
