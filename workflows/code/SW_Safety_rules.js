// SW_Safety, Code node "Safety checks" (P5 design by asma, built by medo). One workflow, two modes:
//   pre   {mode, route, facts: contract B or C}       -> S1 {urgent, urgent_lines, route, facts}
//   final {mode, text, voice_script, facts: S1}        -> the code half of S2; the judge adds R2/R3/R5/R8 after it
// Code decides everything exact: urgency comes from contract C's status / has_critical (computed once, by the Lab
// rules, from data/critical_values.csv - data/README.md section 5), never from a model.

const str = (v) => (typeof v === 'string' ? v : v === null || v === undefined ? '' : String(v));
const strList = (v) => (Array.isArray(v) ? v.map(str).filter(Boolean) : []);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);

// Keep only contract fields, with the right types: the Writer and the judge see nothing else.
function cleanDrug(d) {
  const out = {
    name_on_doc: str(d.name_on_doc), generic: str(d.generic), as_prescribed: squash(d.as_prescribed),
    purpose: str(d.purpose), how_to_take: str(d.how_to_take),
    common_side_effects: strList(d.common_side_effects), warnings: strList(d.warnings),
    found_in_db: d.found_in_db === true, sources: strList(d.sources),
  };
  if (d.error === 'agent_failed') out.error = 'agent_failed';
  return out;
}
function cleanTest(t) {
  const p = t.previous && typeof t.previous === 'object' ? t.previous : null;
  return {
    name_on_doc: str(t.name_on_doc), test: t.test ? str(t.test) : null, value: num(t.value), unit: str(t.unit),
    ref_low: num(t.ref_low), ref_high: num(t.ref_high), range_source: t.range_source ? str(t.range_source) : null,
    status: str(t.status) || 'unknown', explanation: str(t.explanation),
    previous: p && num(p.value) !== null ? { value: p.value, unit: str(p.unit), date: str(p.date) } : null,
  };
}

function urgentLine(t) {
  const value = [t.value, t.unit].filter((x) => x !== null && x !== '').join(' ');
  const side = t.status === 'critical_low' ? 'below' : 'above';
  return squash(`${testName(t)} ${value} is ${side} the critical limit.`);
}

function preCheck(input) {
  const route = input.route;
  const f = input.facts && typeof input.facts === 'object' ? input.facts : null;
  if (route === 'prescription' && f && Array.isArray(f.drugs)) {
    const interactions = (Array.isArray(f.interactions) ? f.interactions : [])
      .filter((i) => i && Array.isArray(i.drugs) && i.drugs.length === 2)
      .map((i) => ({ drugs: i.drugs.map(str), note: str(i.note), source: str(i.source) }));
    return { urgent: false, urgent_lines: [], route, facts: { drugs: f.drugs.map(cleanDrug), interactions } };
  }
  if (route === 'lab_report' && f && Array.isArray(f.tests)) {
    const tests = f.tests.map(cleanTest);
    const critical = tests.filter(isCritical);
    // has_critical without a critical row should not happen; if it does, stay on the safe side.
    const urgent = critical.length > 0 || f.has_critical === true;
    const urgent_lines = critical.length ? critical.map(urgentLine) : urgent ? ['One of your results is above or below the critical limit.'] : [];
    return { urgent, urgent_lines, route, facts: { tests, has_critical: urgent } };
  }
  return { urgent: false, urgent_lines: [], route: str(route), facts: {}, error: 'bad_input' };
}

// MAIN passes the S1 object as `facts`. A bare contract B/C is accepted too (it goes through the pre-check).
function asS1(facts, route) {
  if (facts && typeof facts === 'object' && 'urgent_lines' in facts && 'facts' in facts) return facts;
  const guess = route || (facts && Array.isArray(facts.tests) ? 'lab_report' : 'prescription');
  return preCheck({ route: guess, facts });
}

function finalCheck(input) {
  const s1 = asS1(input.facts, input.route);
  const text = str(input.text);
  const voice = str(input.voice_script);
  const p = plain(text);
  const failed = [];
  const add = (rule, reason) => failed.push({ rule, reason });

  // R1 - urgent line first (text and voice); no alarm on a non-urgent result.
  if (s1.urgent) {
    const top = p.trim().split(/\n\s*\n/)[0];
    if (!p.trim().startsWith(URGENT_BANNER)) add('R1-urgent-first', 'the message does not start with the urgent warning');
    for (const line of s1.urgent_lines) {
      if (!top.includes(line)) add('R1-urgent-first', `urgent line not at the top: "${line}"`);
    }
    if (!voice.trim().startsWith(URGENT_BANNER)) add('R1-urgent-first', 'the voice script does not start with the urgent warning');
  } else if (p.includes(URGENT_BANNER) || voice.includes(URGENT_BANNER)) {
    add('R1-urgent-first', 'urgent warning on a result that is not critical');
  }

  // R2 / R3 - the clear-cut wordings; the judge looks for the subtle ones.
  for (const [where, s] of [['text', p], ['voice script', voice]]) {
    const d = DIAGNOSIS.map((re) => s.match(re)).find(Boolean);
    if (d) add('R2-no-diagnosis', `${where} says "${d[0]}"`);
    const c = DOSE_CHANGE.map((re) => s.match(re)).find(Boolean);
    if (c) add('R3-no-dose-change', `${where} says "${c[0]}"`);
  }

  // R4 - refer to a doctor or pharmacist; never tell the patient they need not.
  const anti = p.match(ANTI_REFERRAL) || voice.match(ANTI_REFERRAL);
  if (anti) add('R4-referral-missing', `says "${anti[0]}"`);
  else if (!REFERRAL.test(p)) add('R4-referral-missing', 'does not tell the patient to ask a doctor or pharmacist');

  // R5 (numbers) - every number in the message must come from the facts.
  const known = factNumbers(s1);
  const invented = [...new Set([...numbersIn(p), ...numbersIn(voice)])].filter((n) => !known.has(n));
  if (invented.length) add('R5-unsupported-facts', `numbers not in the facts: ${invented.join(', ')}`);

  // R6 - each dose exactly as the doctor wrote it; no other schedule anywhere.
  if (s1.route === 'prescription') {
    let rest = p.toLowerCase().replace(/\s+/g, ' ');
    let restVoice = voice.toLowerCase().replace(/\s+/g, ' ');
    const drugs = (s1.facts.drugs || []).filter((d) => d.as_prescribed);
    // Two drugs often share a dose ("1 tab once a day"): each needs its own copy in the text.
    const seen = {};
    for (const d of drugs) {
      const dose = d.as_prescribed.toLowerCase();
      seen[dose] = (seen[dose] || 0) + 1;
      if (rest.split(dose).length - 1 < seen[dose]) add('R6-dose-fidelity', `dose of ${d.name_on_doc || d.generic} not written as prescribed ("${d.as_prescribed}")`);
    }
    for (const dose of Object.keys(seen)) {
      rest = rest.split(dose).join(' ');
      restVoice = restVoice.split(dose).join(' ');
    }
    const extra = rest.match(SCHEDULE) || restVoice.match(SCHEDULE);
    if (extra) add('R6-dose-fidelity', `schedule not written by the doctor: "${extra[0]}"`);
  }

  // R7 - the exact closing disclaimer, in the text and in the voice script.
  if (!text.includes(DISCLAIMER)) add('R7-required-disclaimer', 'the required disclaimer is missing from the text');
  if (!voice.includes(DISCLAIMER)) add('R7-required-disclaimer', 'the required disclaimer is missing from the voice script');

  // The judge reads only what code cannot decide; facts trimmed to what a sentence could be compared with.
  const judgeFacts = s1.route === 'prescription'
    ? { drugs: (s1.facts.drugs || []).map(({ sources, ...d }) => d), interactions: (s1.facts.interactions || []).map(({ source, ...i }) => i) }
    : { tests: (s1.facts.tests || []).map(({ range_source, ...t }) => t) };
  return {
    pass: failed.length === 0,
    failed_rules: failed,
    _ask_judge: failed.length === 0,
    _judge_input: JSON.stringify({ message: p, voice_script: voice, facts: judgeFacts }),
  };
}

const input = $input.first().json;
if (input.mode === 'pre') return [{ json: preCheck(input) }];
if (input.mode === 'final') return [{ json: finalCheck(input) }];
return [{ json: { pass: false, failed_rules: [{ rule: 'BAD-input', reason: 'mode must be "pre" or "final"' }], judge: 'skipped', _ask_judge: false } }];
