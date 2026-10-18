// SW_Writer, Code node "Writer input" (P5 design by asma, built by medo).
// Input: S1 {urgent, urgent_lines, route, facts} + optional feedback[] (judge reasons on a rewrite) + optional
// code_only:true (MAIN's fallback after 2 failed rewrites, or when the judge was unavailable).
// The model is given only what it must put into words: per drug purpose/how to take/side effects/warnings, per
// abnormal lab result its status word and the Lab's explanation, per interaction the label note. Doses, values,
// ranges, dates, urgent lines and the disclaimer are NOT given: SW_Writer's "Assemble message" writes them.
const s1 = $input.first().json || {};
const facts = s1.facts && typeof s1.facts === 'object' ? s1.facts : {};
const route = s1.route;
const items = [];
const interactions = [];

if (route === 'prescription' && Array.isArray(facts.drugs)) {
  facts.drugs.forEach((d, i) => {
    if (d.found_in_db !== true || d.error) return;           // unknown / not checked: fixed sentences, no model
    items.push({ id: `d${i}`, medicine: d.name_on_doc || d.generic, purpose: d.purpose, how_to_take: d.how_to_take,
      common_side_effects: d.common_side_effects || [], warnings: d.warnings || [] });
  });
  const nameOf = (g) => (facts.drugs.find((d) => d.generic === g) || {}).name_on_doc || g;
  (facts.interactions || []).forEach((x, i) => interactions.push({ id: `x${i}`, medicines: x.drugs.map(nameOf), label_note: x.note }));
} else if (route === 'lab_report' && Array.isArray(facts.tests)) {
  facts.tests.forEach((t, i) => {
    // Normal / unknown results are listed by code only. An abnormal result without the Lab's explanation has
    // nothing to put into words: sent to the model it came back as filler ("This test measures ALT", which is not
    // in the facts) - seen in the first v7 run on LAB-001, 18 Oct.
    if (!isAbnormal(t) || !squash(t.explanation)) return;
    items.push({ id: `t${i}`, test: testName(t), result: STATUS_WORDS[t.status], explanation: t.explanation || '' });
  });
}

const n = items.length + interactions.length;
// ~180 words in all: code writes about 50 (names, doses, referral, disclaimer); the first v7 run, with 110 words
// shared, gave 186-235.
const words = Math.max(10, Math.min(35, Math.floor(90 / Math.max(1, n))));
const feedback = (Array.isArray(s1.feedback) ? s1.feedback : [])
  .map((f) => (f && typeof f === 'object' ? `${f.rule || ''}: ${f.reason || ''}` : String(f))).filter(Boolean);
const valid = route === 'prescription' || route === 'lab_report';
const skip = s1.code_only === true || n === 0 || !valid;
const query = JSON.stringify({ document: route === 'lab_report' ? 'lab report' : 'prescription',
  max_words_per_item: words, items, interactions, previous_draft_rejected_because: feedback });
return [{ json: { ...s1, feedback, _skip_llm: skip, _query: query } }];
