// Tests for the code parts of SW_Pharmacist (Person 3): name resolution, as_prescribed, assembly,
// interaction check, contract B shape. Runs the Code nodes exactly as stored in workflows/SW_Pharmacist.json.
// The agent is simulated; the "Interaction text" answers are built from data/chunks/drugs_sections.jsonl,
// the same text Qdrant returns. Usage: node scripts/pharmacist/test_pharmacist.js
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..', '..');
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');
const wf = JSON.parse(read('workflows/SW_Pharmacist.json'));
const code = (name) => wf.nodes.find((n) => n.name === name).parameters.jsCode;
const items = (arr) => arr.map((json) => ({ json }));

const chunks = read('data/chunks/drugs_sections.jsonl').trim().split('\n').map((l) => JSON.parse(l));
const interactionAnswer = (generic) => ({ result: { points: chunks
  .filter((c) => c.metadata.drug_generic === generic && c.metadata.section === 'drug_interactions')
  .map((c) => ({ payload: { content: c.text, metadata: c.metadata } })) } });

// Run the pipeline. agent(resolvedItem) returns what the agent node outputs for that item.
function run(input, agent) {
  const $input1 = { first: () => ({ json: input }), all: () => items([input]) };
  const resolved = new Function('$input', code('Resolve names'))($input1);
  if (resolved.length === 1 && resolved[0].json.no_drugs) {
    return { resolved, out: new Function(code('Empty contract B'))()[0].json };
  }
  const agentOut = resolved.map((r) => ({ json: agent(r.json) }));
  let assembled = null;
  const $ = (name) => ({ all: () => (name === 'Resolve names' ? resolved : assembled) });
  assembled =new Function('$input', '$', code('Assemble drug'))({ all: () => agentOut }, $);
  const http = assembled.map((a) => ({ json: interactionAnswer(a.json.generic) }));
  const out = new Function('$input', '$', code('Contract B'))({ all: () => http }, $)[0].json;
  return { resolved: resolved.map((r) => r.json), out };
}

const goodAgent = (r) => ({ output: r.in_corpus
  ? { found: true, purpose: `Used for ${r.generic}.`, how_to_take: 'With food, as your doctor wrote.',
      common_side_effects: ['a', 'b', 'c', 'd', 'e'], warnings: ['w1', 'w2', 'w3', 'w4'],
      sources: ['indications_and_usage', 'adverse_reactions', 'made_up_section'] }
  : { found: false, purpose: '', how_to_take: '', common_side_effects: [], warnings: [], sources: [] } });

let fail = 0;
const check = (name, ok, detail = '') => { if (!ok) fail++; console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  ' + detail : ''}`); };
const isContractB = (o) => Array.isArray(o.drugs) && Array.isArray(o.interactions) && o.drugs.every((d) =>
  ['name_on_doc', 'generic', 'as_prescribed', 'purpose', 'how_to_take'].every((k) => typeof d[k] === 'string')
  && Array.isArray(d.common_side_effects) && Array.isArray(d.warnings) && Array.isArray(d.sources)
  && typeof d.found_in_db === 'boolean' && (!('error' in d) || d.error === 'agent_failed'))
  && o.interactions.every((i) => Array.isArray(i.drugs) && i.drugs.length === 2 && typeof i.note === 'string' && typeof i.source === 'string');

// 1. Name resolution and as_prescribed
const RX1 = JSON.parse(read('test_set/ground_truth/RX-001.json'));
const RX2 = JSON.parse(read('test_set/ground_truth/RX-002.json'));
const r1 = run({ drugs: RX1.drugs }, goodAgent);
check('RX-001 resolves', JSON.stringify(r1.resolved.map((r) => r.generic)) === JSON.stringify(['amoxicillin', 'ibuprofen', 'lisinopril']),
  JSON.stringify(r1.resolved.map((r) => r.generic)));
check('TID -> 3 times a day', r1.resolved[0].as_prescribed === '1 capsule 3 times a day for 7 days', r1.resolved[0].as_prescribed);
check('BID PRN -> twice a day as needed', r1.resolved[1].as_prescribed === '1 tab twice a day as needed', r1.resolved[1].as_prescribed);
const r2 = run({ drugs: RX2.drugs }, goodAgent);
check('RX-002: Augmentin -> amoxicillin and clavulanate potassium', r2.resolved[0].generic === 'amoxicillin and clavulanate potassium' && r2.resolved[0].in_corpus);
check('RX-002: Gliclazide not in corpus', r2.resolved[1].in_corpus === false && r2.resolved[1].generic === 'gliclazide');
check('RX-002: Metformin -> metformin hydrochloride', r2.resolved[2].generic === 'metformin hydrochloride');
check('QHS -> at bedtime', r2.resolved[3].as_prescribed === '1 tab at bedtime', r2.resolved[3].as_prescribed);
const odd = run({ drugs: [{ name: 'GLUCOPHAGE XR 500mg', dose: '1 tab', frequency: 'q8h', duration: 'x 10 days' }, { name: 'Doliprane' }, { name: 'paracetamol' }, { name: 'Ventolin' }] }, goodAgent).resolved;
check('brand with strength/suffix', odd[0].generic === 'metformin hydrochloride', odd[0].generic);
check('q8h + "x 10 days"', odd[0].as_prescribed === '1 tab every 8 hours for 10 days', odd[0].as_prescribed);
check('Tunisian brand / INN names', odd[1].generic === 'acetaminophen' && odd[2].generic === 'acetaminophen' && odd[3].generic === 'albuterol sulfate');
check('missing dose fields -> empty as_prescribed', odd[1].as_prescribed === '');

// 2. Assembly (code keeps control of the facts)
const d0 = r1.out.drugs[0];
check('contract B shape (RX-001)', isContractB(r1.out));
check('max 4 side effects, 3 warnings', d0.common_side_effects.length === 4 && d0.warnings.length === 3);
check('unknown source ids dropped', JSON.stringify(d0.sources) === JSON.stringify(['indications_and_usage', 'adverse_reactions']), JSON.stringify(d0.sources));
const glic = r2.out.drugs[1];
check('gliclazide: found_in_db false, no facts', glic.found_in_db === false && !glic.purpose && !glic.warnings.length);
const failed = run({ drugs: RX1.drugs.slice(0, 1) }, () => ({ error: 'The model is overloaded' })).out;
check('agent error -> found_in_db false + error "agent_failed" (not "not in database")',
  failed.drugs[0].found_in_db === false && failed.drugs[0].error === 'agent_failed' && isContractB(failed));
check('normal drug has no error field', !('error' in r1.out.drugs[0]));
const toolDown = run({ drugs: RX1.drugs.slice(1, 2) }, () => ({ output: { found: false, purpose: '', how_to_take: '', common_side_effects: [], warnings: [], sources: [] } })).out;
check('in-corpus drug answered "not found" (search failed) -> error agent_failed', toolDown.drugs[0].error === 'agent_failed');
check('out-of-corpus drug "not found" -> no error (really unknown)', !('error' in r2.out.drugs[1]));
const lying = run({ drugs: RX1.drugs.slice(0, 1) }, () => ({ output: { found: true, purpose: '', how_to_take: 'x', common_side_effects: ['x'], warnings: [], sources: [] } })).out;
check('found=true but no purpose/warnings -> not found', lying.drugs[0].found_in_db === false);
const asString = run({ drugs: RX1.drugs.slice(0, 1) }, (r) => ({ output: JSON.stringify(goodAgent(r).output) })).out;
check('agent output as JSON string is parsed', asString.drugs[0].found_in_db === true);

// 2b. The label's schedule never reaches the patient (seen in real runs on 18 Oct)
const howTo = (txt) => run({ drugs: RX1.drugs.slice(0, 1) }, () => ({ output: { found: true, purpose: 'p', how_to_take: txt,
  common_side_effects: [], warnings: [], sources: ['dosage_and_administration'] } })).out.drugs[0].how_to_take;
check('metformin case: "once daily with the evening meal" is dropped',
  howTo('Swallow tablets whole and never crush, cut, or chew. Take once daily with the evening meal, as your doctor wrote.')
  === 'Swallow tablets whole and never crush, cut, or chew, as your doctor wrote.', howTo('Swallow tablets whole and never crush, cut, or chew. Take once daily with the evening meal, as your doctor wrote.'));
check('amoxicillin case: "every 8 hours or every 12 hours" sentence dropped -> neutral fallback',
  howTo('Take it every 8 hours or every 12 hours, as your doctor wrote.') === 'Take it as your doctor wrote.');
check('food advice kept and suffix added', howTo('Take it with food to avoid an upset stomach.') === 'Take it with food to avoid an upset stomach, as your doctor wrote.');
check('suffix not doubled', howTo('Take it with food, as your doctor wrote.') === 'Take it with food, as your doctor wrote.');
check('empty how_to_take -> neutral line', howTo('') === 'Take it as your doctor wrote.');
check('"twice a day" / "at bedtime" / "in the morning" all dropped',
  ['Take it twice a day.', 'Take it at bedtime.', 'Swallow it whole. Best taken in the morning.'].map(howTo).join('|')
  === 'Take it as your doctor wrote.|Take it as your doctor wrote.|Swallow it whole, as your doctor wrote.');

// 3. Interactions (real label text)
const pair = (o, a, b) => o.interactions.find((i) => i.drugs.includes(a) && i.drugs.includes(b));
const il = pair(r1.out, 'ibuprofen', 'lisinopril');
check('RX-001: ibuprofen + lisinopril found', Boolean(il), il ? `"${il.note.slice(0, 90)}" (${il.source})` : '');
const contract = JSON.parse(read('contracts/examples/pharmacist/input.json'));
const ce = run(contract, goodAgent).out;
check('contract example: lisinopril + ibuprofen found', Boolean(pair(ce, 'lisinopril', 'ibuprofen')));
const wa = run({ drugs: [{ name: 'Coumadin' }, { name: 'Aspirin' }] }, goodAgent).out;
check('warfarin + aspirin found', Boolean(pair(wa, 'warfarin sodium', 'aspirin')), pair(wa, 'warfarin sodium', 'aspirin')?.note.slice(0, 90));
const ss = run({ drugs: [{ name: 'Zoloft' }, { name: 'Tramadol' }] }, goodAgent).out;
check('sertraline + tramadol found', Boolean(pair(ss, 'sertraline hydrochloride', 'tramadol hydrochloride')));
const none = run({ drugs: [{ name: 'Amoxicillin' }, { name: 'Loratadine' }] }, goodAgent).out;
check('amoxicillin + loratadine: no interaction', none.interactions.length === 0, JSON.stringify(none.interactions).slice(0, 120));
const diur = run({ drugs: [{ name: 'Lasix' }, { name: 'Spironolactone' }, { name: 'Lisinopril' }] }, goodAgent).out;
check('no false positive: furosemide + spironolactone (only "diuretics" in a lithium sentence)', !pair(diur, 'furosemide', 'spironolactone'));
check('spironolactone + lisinopril found by name (hyperkalemia)', /spironolactone/i.test(pair(diur, 'lisinopril', 'spironolactone')?.note || ''));
check('interaction notes are label text (<= ~470 chars)', [il, ...ce.interactions].every((i) => i.note.length < 470));

// 4. Bad input
const empty = run({ drugs: [] }, goodAgent).out;
check('empty drug list -> empty contract B', JSON.stringify(empty) === '{"drugs":[],"interactions":[]}');
const missing = run({}, goodAgent).out;
check('missing drugs field -> empty contract B', JSON.stringify(missing) === '{"drugs":[],"interactions":[]}');

console.log(`\n${fail ? fail + ' FAILED' : 'all passed'}`);
process.exit(fail ? 1 : 0);
