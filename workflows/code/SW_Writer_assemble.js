// SW_Writer, Code node "Assemble message" -> contract W {text, voice_script} (+ writer, dropped_sentences).
// The model writes words; code writes everything that must be exact:
//   urgent block first (S1's lines, verbatim)      -> R1 by construction
//   each dose = as_prescribed, verbatim             -> R6 by construction
//   values, units, ranges, previous result          -> copied from contract C, never retyped by a model
//   referral sentences and the exact disclaimer     -> R4, R7 by construction
// Model sentences that carry a number absent from the facts, or (prescriptions) a schedule, are dropped, like the
// Pharmacist's schedule filter. If the model gave nothing usable, the message is built from the facts alone
// ("code_only"): shorter, but complete and safe - it is also MAIN's fallback when the final check keeps failing.
const prep = $('Writer input').first().json;
const got = $input.first().json || {};
const llm = !prep._skip_llm && got.output && typeof got.output === 'object' && !got.error ? got.output : null;
const facts = prep.facts || {};
const route = prep.route;
const known = factNumbers({ urgent_lines: prep.urgent_lines, facts });
let dropped = 0;

function clean(textIn) {
  const sentences = plain(textIn).replace(/\s+/g, ' ').trim().split(/(?<=[.!?])\s+/).filter(Boolean);
  const kept = sentences.filter((s) => {
    const bad = numbersIn(s).some((x) => !known.has(x)) || (route === 'prescription' && SCHEDULE.test(s));
    if (bad) dropped++;
    return !bad;
  });
  return kept.join(' ');
}
const fromModel = {};
for (const it of llm ? [...(llm.items || []), ...(llm.interactions || [])] : []) {
  if (it && it.id) fromModel[it.id] = clean(it.text);
}
const sentence = (s) => { const t = squash(s); return !t ? '' : /[.!?]$/.test(t) ? t : `${t}.`; };
const list = (xs) => (xs.length <= 1 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs[xs.length - 1]}`);
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const day = (iso) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ''); return m ? `${+m[3]} ${MONTHS[+m[2] - 1]} ${m[1]}` : iso; };
const spoken = (name) => squash(String(name).replace(/\(.*?\)/g, ' ').replace(/,/g, ' '));   // "Glucose, fasting" -> "Glucose fasting"
const sameUnit = (a, b) => squash(a).toLowerCase().replace(/\s/g, '') === squash(b).toLowerCase().replace(/\s/g, '');

const blocks = [];
const voice = [];
if (prep.urgent) {
  const lines = prep.urgent_lines && prep.urgent_lines.length ? prep.urgent_lines : [];
  blocks.push([`<b>${URGENT_BANNER}</b>`, ...lines.map(esc), URGENT_ACTION].join(' '));
  const crit = (facts.tests || []).filter(isCritical);
  voice.push(URGENT_BANNER, ...(crit.length
    ? crit.map((t) => `Your ${spoken(testName(t))} result is far ${t.status === 'critical_low' ? 'below' : 'above'} the safe limit.`)
    : ['One of your results is far outside the safe limit.']), URGENT_ACTION);
}

let voiceMiddle = '';
if (route === 'prescription') {
  const drugs = facts.drugs || [];
  const rows = drugs.map((d, i) => {
    const name = esc(drugName(d));
    const dose = d.as_prescribed ? `: ${esc(d.as_prescribed)}.` : ': the dose could not be read, please check your paper prescription.';
    let body;
    if (d.error === 'agent_failed') body = NOT_CHECKED;
    else if (d.found_in_db !== true) body = NOT_IN_DB;
    else body = fromModel[`d${i}`] || clean([sentence(d.purpose),
      (d.common_side_effects || []).length ? `Common side effects: ${d.common_side_effects.slice(0, 3).join(', ')}.` : ''].join(' '));
    return `• <b>${name}</b>${dose} ${esc(body)}`.trim();
  });
  blocks.push(['<b>Your prescription</b>', ...rows].join('\n'));
  const nameOf = (g) => { const d = drugs.find((x) => x.generic === g); return d ? drugName(d) : g; };
  (facts.interactions || []).forEach((x, i) => {
    const body = fromModel[`x${i}`] || sentence(x.note);
    blocks.push(`⚠️ <b>${esc(list(x.drugs.map(nameOf)))} together:</b> ${esc(body)} ${ASK_TOGETHER}`);
  });
  voiceMiddle = (llm && clean(llm.voice_script)) || `Your prescription lists ${list(drugs.map(drugName))}.`;
  voiceMiddle += ` ${TAKE_AS_WRITTEN}`;
} else if (route === 'lab_report') {
  const tests = facts.tests || [];
  const rows = [];
  tests.forEach((t, i) => {
    if (!isAbnormal(t)) return;
    const value = [t.value, t.unit].filter((x) => x !== null && x !== '').join(' ');
    const range = t.ref_low !== null && t.ref_high !== null ? `normal range ${t.ref_low}–${t.ref_high}`
      : t.ref_high !== null ? `normal: up to ${t.ref_high}` : t.ref_low !== null ? `normal: at least ${t.ref_low}` : 'no range given';
    const where = t.range_source === 'default' ? ', usual adult range' : '';
    const body = fromModel[`t${i}`] || clean(t.explanation);
    const prev = t.previous && sameUnit(t.previous.unit, t.unit) ? ` Last time (${day(t.previous.date)}): ${t.previous.value} ${t.previous.unit}.` : '';
    rows.push(`• <b>${esc(testName(t))}</b> ${esc(value)}: ${STATUS_WORDS[t.status]} (${esc(range + where)}). ${esc(body)}${esc(prev)} ${ASK_ABOUT_RESULT}`.replace(/ {2,}/g, ' '));
  });
  const normal = tests.filter((t) => t.status === 'normal').map(testName);
  const unknown = tests.filter((t) => !isAbnormal(t) && t.status !== 'normal').map(testName);
  if (normal.length) rows.push(`In the normal range: ${esc(normal.join(', '))}.`);
  if (unknown.length) rows.push(`Not checked (no range we could use): ${esc(unknown.join(', '))}.`);
  blocks.push(['<b>Your lab results</b>', ...rows].join('\n'));
  const abnormal = tests.filter(isAbnormal).map((t) => spoken(testName(t)));
  voiceMiddle = (llm && clean(llm.voice_script)) || (abnormal.length
    ? `These results are outside the normal range: ${list(abnormal)}.`
    : 'The results we could check are in the normal range.');
}

blocks.push(CLOSING, `<i>${DISCLAIMER}</i>`);
voice.push(voiceMiddle, CLOSING, DISCLAIMER);
const valid = route === 'prescription' || route === 'lab_report';
return [{ json: valid
  ? { text: blocks.join('\n\n'), voice_script: voice.filter(Boolean).join(' ').replace(/\s+/g, ' ').trim(),
      writer: llm ? 'llm' : 'code_only', dropped_sentences: dropped }
  : { text: '', voice_script: '', writer: 'none', dropped_sentences: 0, error: 'bad_input' } }];
