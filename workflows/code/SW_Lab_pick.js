// SW_Lab, Code node "Pick abnormal": which results need an explanation. Only abnormal ones (low / high / critical):
// a normal result needs no explaining, and every explanation costs model calls on the free tier. Status comes from
// P4's rules (code) - the model never decides it. One item per distinct test key; none -> a marker item.
const seen = new Set();
const out = [];
for (const item of $input.all()) {
  const r = item.json || {};
  if (!r.test || !/^(low|high|critical_low|critical_high)$/.test(String(r.status)) || seen.has(r.test)) continue;
  seen.add(r.test);
  const direction = { low: 'low', high: 'high', critical_low: 'very low', critical_high: 'very high' }[r.status];
  out.push({ json: { test: r.test, name_on_doc: r.name_on_doc || r.test, direction } });
}
return out.length ? out : [{ json: { none: true } }];
