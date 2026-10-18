// SW_Lab, Code node "Contract C". The functions of P4's rules file (convert, round, toContractC) are pasted above
// this body by scripts/lab/build_sw_lab.py, so there is one copy of the conversion table.
// - explanation: only for abnormal results, from the agent (digit-free, <= 3 sentences); '' otherwise
// - previous: the stored value (canonical unit) converted back into the unit PRINTED ON THIS DOCUMENT; if it cannot
//   be converted, no trend is shown (never compare two values in different units)
// - a SW_History failure (error item) simply means no trend: the explanation of today's result is still delivered
const payload = $('History payload').first().json;
const rows = $('Lab rules').all().map((i) => i.json);
const hist = $input.first().json || {};
const previous = hist && typeof hist.previous === 'object' && hist.previous ? hist.previous : {};
const explanations = payload.explanations || {};
const abnormal = /^(low|high|critical_low|critical_high)$/;
for (const r of rows) {
  r.explanation = r.test && abnormal.test(String(r.status)) && explanations[r.test] ? explanations[r.test] : '';
  r.previous = null;
  const p = r.test ? previous[r.test] : null;
  if (p && typeof p.value_std === 'number' && r.unit) {
    const v = convert(r.test, p.value_std, p.unit_std, r.unit);
    if (v !== null) r.previous = { value: round(v), unit: r.unit, date: p.date };
  }
}
return [{ json: toContractC(rows) }];
