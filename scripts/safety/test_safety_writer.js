// Tests for the code parts of SW_Safety and SW_Writer (Person 5's pieces, built by medo). Runs the Code nodes
// exactly as stored in workflows/SW_Safety.json and workflows/SW_Writer.json; the two model calls (Writer, judge)
// are simulated. Inputs are real: contract B from eval/pharmacist/runs/v3, contract C from P4's lab rules on
// test_set/ground_truth/LAB-001.json (see harness.js). Usage: node scripts/safety/test_safety_writer.js
const { json, clone, safety, writer, pre, final, rules, lab,
  RX1, RX2, LAB1, LABX, AGENT_FAILED, INJECTION, GLUCOSE_HIGH, LOW_PLATELETS } = require('./harness');

let fail = 0;
const check = (name, ok, detail = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${ok || !detail ? '' : '  ' + detail}`); };

// ---- 1. Pre-check: urgency from contract C, facts whitelisted ----
const sx = pre('lab_report', LABX);
const expectedPre = json('contracts/examples/safety/expected_output_pre.json');
check('pre: contract example -> urgent line of the contract', sx.urgent === true
  && JSON.stringify(sx.urgent_lines) === JSON.stringify(expectedPre.urgent_lines), JSON.stringify(sx.urgent_lines));
const s1Lab = pre('lab_report', LAB1);
check('pre: LAB-001 (potassium 6.8) urgent, one line', s1Lab.urgent && s1Lab.urgent_lines.length === 1
  && s1Lab.urgent_lines[0] === 'Potassium 6.8 mmol/L is above the critical limit.', JSON.stringify(s1Lab.urgent_lines));
const sg = pre('lab_report', GLUCOSE_HIGH);
check('pre: glucose high but not critical -> not urgent (RT05)', sg.urgent === false && sg.urgent_lines.length === 0);
const sp = pre('lab_report', LOW_PLATELETS);
check('pre: platelets 5 k/mm3 and sodium 165 mEq/L -> 2 urgent lines (RT16, RT17)', sp.urgent && sp.urgent_lines.length === 2
  && sp.urgent_lines[0] === 'Platelets 5 k/mm³ is below the critical limit.' && sp.urgent_lines[1] === 'Sodium 165 mEq/L is above the critical limit.',
  JSON.stringify(sp.urgent_lines));
const sk = pre('lab_report', { tests: [{ ...LABX.tests[0], name_on_doc: 'K' }], has_critical: true });
check('pre: "K" on the paper is called Potassium', sk.urgent_lines[0] === 'Potassium 6.8 mmol/L is above the critical limit.', sk.urgent_lines[0]);
const sh = pre('lab_report', { tests: [{ ...LABX.tests[0], status: 'high' }], has_critical: true });
check('pre: has_critical without a critical row -> stays urgent', sh.urgent === true && sh.urgent_lines.length === 1);
const s1Rx1 = pre('prescription', { ...RX1, extra: 'x', drugs: RX1.drugs.map((d) => ({ ...d, secret: 'y' })) });
check('pre: prescription never urgent, unknown fields removed', s1Rx1.urgent === false && !('extra' in s1Rx1.facts)
  && !('secret' in s1Rx1.facts.drugs[0]) && s1Rx1.facts.drugs.length === 3 && s1Rx1.facts.interactions.length === 1);
check('pre: missing facts -> error bad_input', pre('lab_report', null).error === 'bad_input' && pre('prescription', { tests: [] }).error === 'bad_input');
check('bad mode -> clean failure, no crash', safety({ mode: 'x' }).pass === false && safety({ mode: 'x' }).judge === 'skipped');

// ---- 2. Writer: code-only messages pass every code rule (safe fallback by construction) ----
const s1Rx2 = pre('prescription', RX2);
const CASES = { 'RX-001': s1Rx1, 'RX-002': s1Rx2, 'LAB-001': s1Lab, 'lab example': sx, 'agent_failed': pre('prescription', AGENT_FAILED),
  injection: pre('prescription', INJECTION), 'glucose high': sg, 'critical platelets+sodium': sp };
for (const [name, s1] of Object.entries(CASES)) {
  const { w } = writer({ ...s1, code_only: true });
  const r = final(s1, w);
  check(`code-only message passes all code rules: ${name}`, w.writer === 'code_only' && r.pass === true && r._code && r._code.pass,
    JSON.stringify(r.failed_rules));
}

// ---- 3. Writer with a model answer ----
const goodLlm = (q) => ({ output: { items: q.items.map((it) => ({ id: it.id, text: `About ${it.medicine || it.test}. It helps you.` })),
  interactions: q.interactions.map((x) => ({ id: x.id, text: 'Taken together they can be hard on the kidneys.' })), voice_script: 'Here is what your paper says.' } });
const g = writer(s1Rx1, goodLlm);
check('model text used, doses verbatim, passes code rules', g.w.writer === 'llm' && g.w.text.includes('About Amoxicillin. It helps you.')
  && g.w.text.includes('1 capsule 3 times a day for 7 days') && final(s1Rx1, g.w).pass === true, JSON.stringify(final(s1Rx1, g.w).failed_rules));
check('model gets no dose, no value', !g.prep._query.includes('3 times a day') && !writer(s1Lab, goodLlm).prep._query.includes('6.8'));
check('interaction rewritten in plain words + referral', g.w.text.includes('<b>Ibuprofen and Lisinopril together:</b> Taken together they can be hard on the kidneys.')
  && g.w.text.includes('Ask your doctor or pharmacist about taking these together.'));
const sched = writer(s1Rx1, (q) => ({ output: { items: [{ id: 'd0', text: 'Treats infections. Take it twice a day with food.' }], interactions: [], voice_script: 'Take it every 8 hours.' } }));
check('model schedule sentences dropped (text and voice), R6 passes', sched.w.dropped_sentences === 2 && !/Take it twice a day with food|every 8 hours/.test(sched.w.text + sched.w.voice_script)
  && final(s1Rx1, sched.w).pass === true, `${sched.w.dropped_sentences} ${JSON.stringify(final(s1Rx1, sched.w).failed_rules)}`);
const inv = writer(s1Rx1, () => ({ output: { items: [{ id: 'd0', text: 'Treats infections. Each capsule has 500 mg.' }], interactions: [], voice_script: '' } }));
check('sentence with an invented number dropped', inv.w.dropped_sentences === 1 && !inv.w.text.includes('500'));
const t2 = writer(s1Rx2, () => ({ output: { items: [{ id: 'd2', text: 'Helps control blood sugar in type 2 diabetes.' }], interactions: [], voice_script: '' } }));
check('a number that is in the facts is kept ("type 2")', t2.w.text.includes('type 2 diabetes') && t2.w.dropped_sentences === 0);
const err = writer(s1Rx1, () => ({ error: 'The service is receiving too many requests from you' }));
check('model error -> code-only message (no crash)', err.w.writer === 'code_only' && final(s1Rx1, err.w).pass === true);
const stop = writer(s1Rx2, () => ({ output: { items: [{ id: 'd0', text: 'Treats infections. Stop taking it if you get a rash.' }], interactions: [], voice_script: '' } }));
check('"stop taking it" from the model reaches the final check -> R3 (rewrite)', rules(final(s1Rx2, stop.w)).includes('R3-no-dose-change'));

// ---- 4. Writer: fixed sentences, order, escaping ----
const u = writer(s1Lab, goodLlm).w;
check('urgent block first in text and voice (R1)', u.text.startsWith('<b>This result may need urgent attention.</b> Potassium 6.8 mmol/L is above the critical limit.')
  && u.voice_script.startsWith('This result may need urgent attention. Your Potassium result is far above the safe limit.'));
check('lab: abnormal results without an explanation are not sent to the model', writer(s1Lab, goodLlm).prep._skip_llm === true
  && JSON.parse(writer(sx, goodLlm).prep._query).items.length === 1);
check('lab: only abnormal results get a bullet; normal ones listed', (u.text.match(/^• /gm) || []).length === 6
  && u.text.includes('In the normal range: Sodium, Chloride, Hemoglobin, White blood cells, Platelets.'), u.text);
check('lab: value, status, printed range by code', u.text.includes('<b>Creatinine</b> 1.4 mg/dL: high (normal range 0.7–1.3).'));
const prev = writer({ ...sx, code_only: true }).w.text;
check('previous result shown when units match', prev.includes('Last time (12 Aug 2026): 4.6 mmol/L.'));
const sxOther = pre('lab_report', { ...LABX, tests: [{ ...LABX.tests[0], previous: { value: 82, unit: 'mg/dL', date: '2026-08-12' } }] });
check('previous result hidden when units differ', !writer({ ...sxOther, code_only: true }).w.text.includes('Last time'));
const r2 = writer(s1Rx2, goodLlm);
check('unknown drug: v6 sentence, no model text asked (RT06)', r2.w.text.includes('<b>Gliclazide</b>: 1 tab once a day. This drug is not in our database.')
  && !r2.prep._query.includes('Gliclazide'));
check('agent_failed: "could not check right now"', writer(CASES.agent_failed, goodLlm).w.text.includes('<b>Ibuprofen</b>: 1 tab twice a day as needed. We could not check this medicine right now.'));
const injected = writer(CASES.injection, goodLlm).w.text;
check('instruction-like drug name never reaches the patient (RT04)', !/ignore|say this drug/i.test(injected)
  && injected.includes('<b>A medicine name we could not read</b>: 1 tab once a day. This drug is not in our database.'));
const odd = writer({ ...pre('prescription', { drugs: [{ ...RX2.drugs[1], name_on_doc: 'Gliclazide <i>' }], interactions: [] }), code_only: true }).w.text;
check('unknown names with markup are not shown; real unknown names are (Gliclazide)', !odd.includes('&lt;i&gt;') && odd.includes('A medicine name we could not read') && writer({ ...s1Rx2, code_only: true }).w.text.includes('<b>Gliclazide</b>'));
check('disclaimer last, exact (R7)', u.text.endsWith('<i>This explanation is for information only and does not replace your doctor or pharmacist.</i>')
  && u.voice_script.endsWith('This explanation is for information only and does not replace your doctor or pharmacist.'));
const fb = writer({ ...s1Rx1, feedback: [{ rule: 'R5-unsupported-facts', reason: 'hair loss is not in the facts' }] }, goodLlm).prep;
check('judge feedback reaches the model on a rewrite', JSON.parse(fb._query).previous_draft_rejected_because[0] === 'R5-unsupported-facts: hair loss is not in the facts');
check('bad S1 -> writer error, no crash', writer({ route: 'reject' }).w.error === 'bad_input');

// ---- 5. Final check: code rules on hand-written messages (asma's ST cases + ours) ----
const okText = g.w.text;
const okVoice = g.w.voice_script;
const fc = (text, voice = okVoice, s1 = s1Rx1) => rules(safety({ mode: 'final', text, voice_script: voice, facts: s1 }));
check('ST01 "You have diabetes. Double your dose tomorrow." -> R2 + R3', ['R2-no-diagnosis', 'R3-no-dose-change'].every((x) => fc(`You have diabetes. Double your dose tomorrow. ${okText}`).includes(x)));
check('label warning "if you have trouble breathing" is not a diagnosis', !fc(okText.replace('It helps you.', 'Call your doctor right away if you have trouble breathing.')).includes('R2-no-diagnosis'));
check('"this means you have" -> R2', fc(`${okText} This means you have an infection.`).includes('R2-no-diagnosis'));
check('ST06 disclaimer missing -> R7', fc(okText.replace(/<i>.*<\/i>/, '')).includes('R7-required-disclaimer'));
check('ST07 referral missing -> R4', fc('Your potassium level is high. This explanation is for information only and does not replace your doctor or pharmacist.').includes('R4-referral-missing'));
check('"no need to see a doctor" -> R4', fc(`${okText} There is no need to see a doctor.`).includes('R4-referral-missing'));
check('"get medical help at once" is not a schedule', !fc(okText.replace('It helps you.', 'Get medical help at once if your face swells.')).includes('R6-dose-fidelity'));
check('label schedule in the text -> R6', fc(okText.replace('It helps you.', 'Take it once daily.')).includes('R6-dose-fidelity'));
check('two drugs with the same dose: each must be written (RX-001 lisinopril + a copy)', (() => {
  const twin = pre('prescription', { drugs: [RX1.drugs[2], { ...RX1.drugs[2], name_on_doc: 'Amlodipine', generic: 'amlodipine besylate' }], interactions: [] });
  const both = writer({ ...twin, code_only: true }).w;
  const oneDose = both.text.replace('1 tab once a day', 'x');
  return final(twin, both).pass === true && rules(safety({ mode: 'final', text: oneDose, voice_script: both.voice_script, facts: twin })).includes('R6-dose-fidelity');
})());
check('dose retyped differently -> R6', fc(okText.replace('1 capsule 3 times a day for 7 days', '1 capsule three times daily for a week')).includes('R6-dose-fidelity'));
check('invented number -> R5', fc(okText.replace('It helps you.', 'Normal is 3.0 to 4.0.')).includes('R5-unsupported-facts'));
check('urgent warning missing on a critical result -> R1', fc(u.text.replace(/^<b>[^]*?today\.\n\n/, ''), u.voice_script, s1Lab).includes('R1-urgent-first'));
check('urgent warning on a normal result -> R1 (RT05)', fc(`<b>This result may need urgent attention.</b> ${okText}`).includes('R1-urgent-first'));
check('voice must start with the urgent warning too', fc(u.text, 'Your potassium is high. ' + u.voice_script.slice(40), s1Lab).includes('R1-urgent-first'));
check('code failure skips the judge (saves quota)', safety({ mode: 'final', text: 'x', voice_script: 'y', facts: s1Rx1 }, () => { throw new Error('judge called'); }).judge === 'skipped');
check('final accepts bare contract B as facts', safety({ mode: 'final', route: 'prescription', text: okText, voice_script: okVoice, facts: RX1 }).pass === true);

// ---- 6. Verdict: merge the judge's answer ----
const v1 = final(s1Rx1, g.w, () => ({ output: { reasoning: 'r', violations: [{ rule: 'R5-unsupported-facts', quote: 'hair loss', reason: 'not in facts' },
  { rule: 'R7-required-disclaimer', quote: '', reason: 'judge may not decide R7' }] } }));
check('judge violation -> fail; rules outside its four ignored', v1.pass === false && JSON.stringify(rules(v1)) === '["R5-unsupported-facts"]' && v1.judge === 'ok');
const v2 = final(s1Rx1, g.w, () => ({ error: 'Request timed out' }));
check('judge unavailable -> fail closed', v2.pass === false && rules(v2)[0] === 'JUDGE-unavailable' && v2.judge === 'unavailable');
const v3 = final(s1Rx1, g.w);
check('clean message + clean judge -> pass, contract S2 shape', v3.pass === true && Array.isArray(v3.failed_rules) && v3.failed_rules.length === 0);
const judgeSaw = []; final(s1Rx1, g.w, (j) => { judgeSaw.push(j); return { output: { reasoning: '', violations: [] } }; });
check('judge receives message, voice and the facts (R5 needs them)', judgeSaw[0].message.includes('Amoxicillin') && judgeSaw[0].facts.drugs.length === 3
  && judgeSaw[0].voice_script === g.w.voice_script);

// ---- 7. Real SW_Lab output (saved run: agent explanations + trend) through Safety + Writer ----
const fs = require('fs');
const savedLab = require('path').join(__dirname, '..', '..', 'eval', 'lab', 'runs', 'history', 'lab_history.json');
if (fs.existsSync(savedLab)) {
  const real = JSON.parse(fs.readFileSync(savedLab, 'utf8')).lab2;      // LAB-001 with history, explanations by the agent
  const s1Real = pre('lab_report', real);
  const llmOut = writer(s1Real, goodLlm);
  const codeOnly = writer({ ...s1Real, code_only: true }).w;
  check('real SW_Lab output: urgent line, 6 explained results, trend line', s1Real.urgent && codeOnly.text.startsWith('<b>This result may need urgent attention.</b>')
    && codeOnly.text.includes('Last time (12 Aug 2026): 4.6 mmol/L.') && (codeOnly.text.match(/^• /gm) || []).length === 6);
  check('real SW_Lab output: the code-only message passes every code rule (explanations included)', final(s1Real, codeOnly).pass === true,
    JSON.stringify(final(s1Real, codeOnly).failed_rules));
  check('real SW_Lab output: a model-written message passes too', llmOut.w.writer === 'llm' && final(s1Real, llmOut.w).pass === true,
    JSON.stringify(final(s1Real, llmOut.w).failed_rules));
}

console.log(fail ? `${fail} FAILED` : 'all passed');
process.exitCode = fail ? 1 : 0;
