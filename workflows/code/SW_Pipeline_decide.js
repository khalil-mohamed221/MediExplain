// SW_Pipeline, Code node "Decide" (Person 1): the final check's verdict (S2) decides what happens next.
//   pass                                   -> done, send the Writer's message
//   fail, rewrites left (max 2)            -> back to the Writer with feedback = the failed rules
//   fail, no rewrite left                  -> Writer with code_only (safe by construction)
//   judge unavailable / no verdict at all  -> code_only at once: a rewrite cannot help and "not verified" is "not sent"
const prev = $('After writer').last().json;
const st = prev._state;
const w = prev._w;
const s2 = $input.first().json || {};
const rules = Array.isArray(s2.failed_rules) ? s2.failed_rules : [];

if (s2.pass === true && !s2.error) {
  return [{ json: { action: 'done', text: w.text, voice_script: w.voice_script, writer: w.writer || 'llm', rewrites: st.attempt,
    route: st.s1.route || null, urgent: Boolean(st.s1.urgent) } }];
}
const judgeDown = Boolean(s2.error) || s2.judge === 'unavailable' || typeof s2.pass !== 'boolean'
  || (rules.length > 0 && rules.every((r) => r.rule === 'JUDGE-unavailable'));
const lastResort = judgeDown || st.attempt >= 2;
const feedback = rules.filter((r) => r.rule !== 'JUDGE-unavailable');
return [{ json: { action: 'retry', _state: { ...st, attempt: st.attempt + 1, code_only: lastResort, feedback: lastResort ? [] : feedback } } }];
