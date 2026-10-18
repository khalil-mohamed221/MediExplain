// SW_Pharmacist - "Resolve names" (Code, run once for all items). Owner: Person 3.
// Input: {"drugs": [contract A drugs]}. Output: one item per drug for the agent.
// Brand/short name -> drug key from data/brand_to_generic.csv (injected by scripts/pharmacist/build_sw_pharmacist.py).
// as_prescribed is built in code from the Reader's fields: the Pharmacist never invents or changes a dose.
const KEYS = new Set(__KEYS__);
const ALIASES = __ALIASES__;   // lowercase alias -> drug key

const FREQ = [
  [/\bq\.?i\.?d\.?\b/gi, '4 times a day'], [/\bt\.?i\.?d\.?\b/gi, '3 times a day'],
  [/\bb\.?i\.?d\.?\b/gi, 'twice a day'], [/\bq\.?h\.?s\.?\b/gi, 'at bedtime'], [/\bh\.?s\.?\b/gi, 'at bedtime'],
  [/\bq\.?d\.?\b|\bo\.?d\.?\b/gi, 'once a day'], [/\bq\.?am\b/gi, 'every morning'], [/\bq\.?pm\b/gi, 'every evening'],
  [/\bq\s?(\d+)\s?h\b/gi, 'every $1 hours'], [/\bp\.?r\.?n\.?\b/gi, 'as needed'], [/\ba\.?c\.?\b/gi, 'before meals'],
  [/\bp\.?c\.?\b/gi, 'after meals'], [/\bp\.?o\.?\b/gi, 'by mouth'], [/\bstat\b/gi, 'right away'],
];
const expand = (f) => FREQ.reduce((s, [re, rep]) => s.replace(re, rep), f).replace(/\s+/g, ' ').trim();

function lookup(name) {
  const n = String(name || '').toLowerCase().replace(/\s+/g, ' ').trim();
  if (!n) return null;
  if (KEYS.has(n)) return n;
  if (ALIASES[n]) return ALIASES[n];
  // "Augmentin 625", "Glucophage XR", "Metformin HCl 850 mg tablets"
  const bare = n.replace(/\b\d+([.,]\d+)?\s*(mg|mcg|g|ml|iu|units?|%)?\b/g, ' ')
    .replace(/\b(xr|er|sr|cr|dr|es|la|hcl|tabs?|tablets?|caps?|capsules?|oral|solution|suspension)\b/g, ' ')
    .replace(/\s+/g, ' ').trim();
  if (KEYS.has(bare)) return bare;
  if (ALIASES[bare]) return ALIASES[bare];
  const first = bare.split(' ')[0];
  return ALIASES[first] || (KEYS.has(first) ? first : null);
}

const input = $input.first().json;
const drugs = Array.isArray(input.drugs) ? input.drugs : [];
if (!drugs.length) return [{ json: { no_drugs: true } }];

return drugs.map((d, index) => {
  const key = lookup(d && d.name);
  const duration = d && d.duration ? String(d.duration).replace(/^\s*(x|for)\s*/i, '') : '';
  const as_prescribed = [d && d.dose, d && d.frequency ? expand(String(d.frequency)) : '', duration ? `for ${duration}` : '']
    .filter(Boolean).join(' ');
  return { json: {
    index,
    name_on_doc: (d && d.name) || '',
    generic: key || String((d && d.name) || '').toLowerCase().trim(),
    in_corpus: Boolean(key),
    as_prescribed,
  } };
});
