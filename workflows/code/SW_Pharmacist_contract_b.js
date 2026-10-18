// SW_Pharmacist - "Contract B" (Code, run once for all items). Owner: Person 3.
// Input items: one Qdrant scroll answer per drug = the drug_interactions chunks of its label (drugs_sections).
// Interaction check in CODE: for each pair (A, B), look in A's drug_interactions text for B's name or
// B's class, and the other way round. The note is the label's own words around the match (no LLM,
// nothing invented); the Writer turns it into plain English.
const CLASSES = {
  nsaid: ['nsaids?', 'non-?steroidal anti-?inflammatory'],
  ace: ['ace inhibitors?', 'angiotensin[- ]converting[- ]enzyme'],
  arb: ['angiotensin (ii )?receptor (blockers?|antagonists?)', 'arbs?'],
  diuretic: ['diuretics?'],
  anticoagulant: ['anticoagulants?', 'blood thinn\\w*'],
  antiplatelet: ['antiplatelet( agents?| drugs?)?', 'platelet (aggregation )?inhibitors?'],
  serotonergic: ['ssris?', 'selective serotonin reuptake inhibitors?', 'serotonergic( drugs?)?'],
  statin: ['statins?', 'hmg-?coa reductase inhibitors?'],
  ppi: ['proton pump inhibitors?', 'ppis?'],
  beta_blocker: ['beta[- ]?(adrenergic )?block\\w*'],
  antidiabetic: ['antidiabetic (agents?|drugs?|medications?)', 'hypoglycemic agents?', 'insulin secretagogues?'],
  corticosteroid: ['corticosteroids?'],
  opioid: ['opioids?'],
  cns_depressant: ['benzodiazepines?', 'cns depressants?'],
  quinolone: ['fluoroquinolones?', 'quinolones?'],
  macrolide: ['macrolides?'],
};
const CLASS_OF = {
  'ibuprofen': ['nsaid'], 'naproxen': ['nsaid'], 'diclofenac sodium': ['nsaid'], 'aspirin': ['nsaid', 'antiplatelet'],
  'lisinopril': ['ace'], 'ramipril': ['ace'], 'losartan potassium': ['arb'], 'valsartan': ['arb'],
  'hydrochlorothiazide': ['diuretic'], 'furosemide': ['diuretic'], 'spironolactone': ['diuretic'],
  'warfarin sodium': ['anticoagulant'], 'apixaban': ['anticoagulant'], 'clopidogrel': ['antiplatelet'],
  'sertraline hydrochloride': ['serotonergic'], 'fluoxetine hydrochloride': ['serotonergic'],
  'escitalopram oxalate': ['serotonergic'], 'tramadol hydrochloride': ['opioid', 'serotonergic'],
  'amitriptyline hydrochloride': ['serotonergic'],
  'atorvastatin calcium': ['statin'], 'rosuvastatin calcium': ['statin'], 'simvastatin': ['statin'],
  'omeprazole': ['ppi'], 'pantoprazole sodium': ['ppi'], 'esomeprazole magnesium': ['ppi'],
  'bisoprolol fumarate': ['beta_blocker'], 'metoprolol tartrate': ['beta_blocker'], 'carvedilol': ['beta_blocker'],
  'metformin hydrochloride': ['antidiabetic'], 'glimepiride': ['antidiabetic'], 'sitagliptin': ['antidiabetic'],
  'insulin glargine': ['antidiabetic'],
  'prednisone': ['corticosteroid'], 'prednisolone': ['corticosteroid'], 'fluticasone propionate': ['corticosteroid'],
  'alprazolam': ['cns_depressant'], 'ciprofloxacin': ['quinolone'], 'azithromycin': ['macrolide'],
};

// Words that name drug B inside another label: its generic words (not salts), then its class words.
// Names are searched first (in both labels): class words are noisier ("diuretics" also appears in a
// sentence about lithium). Two drugs of the same class are usually a deliberate combination, so a class
// match between them counts only for classes whose labels warn against combining them.
const SALTS = new Set(['and', 'hydrochloride', 'sodium', 'potassium', 'calcium', 'magnesium', 'besylate',
  'fumarate', 'tartrate', 'oxalate', 'sulfate', 'hyclate', 'propionate']);
const SAME_CLASS_RISK = new Set(['nsaid', 'serotonergic', 'cns_depressant', 'opioid', 'anticoagulant', 'antiplatelet']);
const toRe = (p) => new RegExp(`\\b${p}\\b`, 'i');
const namePatterns = (generic) => generic.split(' ').filter((w) => !SALTS.has(w)).map(toRe);
function classPatterns(target, labelOwner) {
  const own = new Set(CLASS_OF[labelOwner] || []);
  return (CLASS_OF[target] || []).filter((c) => !own.has(c) || SAME_CLASS_RISK.has(c)).flatMap((c) => CLASSES[c]).map(toRe);
}

// The label passage around a match: from the start of its sentence/clause, at most ~300 characters.
// Many labels list interactions as "Diuretics: ... NSAIDS: ... Lithium: ..." without full stops: when the
// match is such a heading, the passage is that one list item.
function passage(text, index) {
  const head = /^[A-Za-z][\w ,()/-]{0,40}:\s/.exec(text.slice(index));
  if (head) {
    const after = text.slice(index + head[0].length);
    const next = after.search(/\s[A-Z][A-Za-z ,()/-]{2,60}:\s|\.\s|•/);
    const len = next >= 0 && next < 300 ? next : Math.min(after.length, 300);
    return (text.slice(index, index + head[0].length + len).trim() + (len === 300 ? '…' : '')).replace(/\s+\.$/, '.');
  }
  const before = text.slice(Math.max(0, index - 200), index);
  const cut = Math.max(before.lastIndexOf('. '), before.lastIndexOf('• '), before.lastIndexOf(': '));
  const space = before.indexOf(' ', Math.max(0, before.length - 120));   // no clause start: begin on a word
  const start = Math.max(0, index - 200) + (cut >= 0 ? cut + 2 : space >= 0 ? space + 1 : before.length);
  const rest = text.slice(index);
  const stop = rest.search(/\.\s|•/);
  const end = index + (stop >= 0 && stop < 260 ? stop + 1 : 260);
  return (start > 0 ? '…' : '') + text.slice(start, end).trim() + (end < text.length && stop < 0 ? '…' : '');
}

const drugs = $('Assemble drug').all().map((i) => i.json);
// Chunk text without its "Drug: X | Section: Y" first line; overlapping chunks joined once.
const texts = $input.all().map((it) => {
  const pts = (it.json.result && it.json.result.points) || [];
  return pts.map((p) => String((p.payload && p.payload.content) || '').replace(/^Drug:[^\n]*\n/, '')).join(' ');
});

const interactions = [];
for (let a = 0; a < drugs.length; a++) {
  for (let b = a + 1; b < drugs.length; b++) {
    const A = drugs[a].generic, B = drugs[b].generic;
    if (!A || !B || A === B) continue;
    let hit = null;
    const sides = [[A, B, texts[a] || ''], [B, A, texts[b] || '']];
    for (const kind of ['name', 'class']) {
      for (const [from, other, text] of sides) {
        for (const re of kind === 'name' ? namePatterns(other) : classPatterns(other, from)) {
          const m = re.exec(text);
          if (m) { hit = { from, note: passage(text, m.index) }; break; }
        }
        if (hit) break;
      }
      if (hit) break;
    }
    if (hit) interactions.push({ drugs: [A, B], note: hit.note, source: `${hit.from}: drug_interactions` });
  }
}

// A drug whose agent failed (quota, timeout) keeps `error: "agent_failed"` next to found_in_db: false,
// so the Writer says "could not check right now" instead of "not in our database".
return [{ json: { drugs, interactions } }];
