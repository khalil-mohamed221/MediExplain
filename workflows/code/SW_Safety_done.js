// SW_Safety, Code node "Return": pre-check result (S1), or a final check that already failed in code
// (the judge is skipped: the Writer must rewrite anyway, so the model call would be wasted quota).
const j = $input.first().json;
const out = Object.fromEntries(Object.entries(j).filter(([k]) => !k.startsWith('_')));
if ('pass' in out && !('judge' in out)) out.judge = 'skipped';
return [{ json: out }];
