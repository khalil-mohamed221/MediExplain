// SW_Pharmacist - "Assemble drug" (Code, run once for all items). Owner: Person 3.
// Joins each agent answer with its resolved drug into one contract B drug entry.
// Code keeps control of: name_on_doc, generic, as_prescribed (never from the LLM), allowed source ids,
// and found_in_db (false when the agent found nothing or failed - then no facts are passed on).
const SECTIONS = new Set(['indications_and_usage', 'dosage_and_administration', 'contraindications',
  'warnings_and_cautions', 'adverse_reactions', 'drug_interactions', 'information_for_patients']);
const resolved = $('Resolve names').all();
const list = (v, max) => (Array.isArray(v) ? v : []).filter((s) => typeof s === 'string' && s.trim()).map((s) => s.trim()).slice(0, max);
const text = (v) => (typeof v === 'string' ? v.trim() : '');

return $input.all().map((item, i) => {
  const r = resolved[i].json;
  let out = item.json.output;
  if (typeof out === 'string') { try { out = JSON.parse(out); } catch (e) { out = null; } }
  let failed = Boolean(item.json.error) || !out || typeof out !== 'object';
  const found = !failed && out.found === true && Boolean(text(out.purpose) || list(out.warnings, 3).length);
  // The drug IS in our database, so "not found" means the label search failed (quota, timeout), not that
  // the drug is unknown. Seen 18 Oct: embedding quota exhausted -> agent said found=false for ibuprofen.
  if (!found && r.in_corpus) failed = true;
  return { json: {
    name_on_doc: r.name_on_doc,
    generic: r.generic,
    as_prescribed: r.as_prescribed,
    purpose: found ? text(out.purpose) : '',
    how_to_take: found ? text(out.how_to_take) : '',
    common_side_effects: found ? list(out.common_side_effects, 4) : [],
    warnings: found ? list(out.warnings, 3) : [],
    found_in_db: found,
    sources: found ? [...new Set(list(out.sources, 7).filter((s) => SECTIONS.has(s)))] : [],
    ...(failed ? { error: 'agent_failed' } : {}),
  } };
});
