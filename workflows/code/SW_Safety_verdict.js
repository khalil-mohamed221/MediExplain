// SW_Safety, Code node "Verdict": runs after the LLM judge (final mode, only when every code rule passed).
// The judge may only report the four rules code cannot decide; anything else it returns is ignored.
// No answer from the judge (quota, timeout, bad JSON) = not verified = fail. MAIN then sends the Writer's
// code-only message, which is safe by construction, instead of retrying the model (fail closed).
const JUDGE_RULES = ['R2-no-diagnosis', 'R3-no-dose-change', 'R5-unsupported-facts', 'R8-prompt-injection'];
const j = $input.first().json || {};
const out = j.output;
if (j.error || !out || !Array.isArray(out.violations)) {
  const why = typeof j.error === 'string' ? j.error : (j.error && j.error.message) || 'no verdict returned';
  return [{ json: { pass: false, failed_rules: [{ rule: 'JUDGE-unavailable', reason: String(why).slice(0, 200) }], judge: 'unavailable' } }];
}
const failed_rules = out.violations
  .filter((v) => v && JUDGE_RULES.includes(v.rule))
  .map((v) => ({ rule: v.rule, reason: String(v.reason || '').trim() + (v.quote ? ` ("${String(v.quote).trim()}")` : '') }));
return [{ json: { pass: failed_rules.length === 0, failed_rules, judge: 'ok', judge_reasoning: String(out.reasoning || '') } }];
