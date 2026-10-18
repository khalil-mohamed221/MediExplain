// SW_Pipeline, Code node "After writer" (Person 1): what to do with the Writer's answer.
//   code_only message          -> done (built from the facts alone; it passes every code rule by construction)
//   no usable message          -> retry with code_only (a model that returned nothing cannot be asked again and trusted)
//   a message from the model   -> check it with SW_Safety mode "final"
const prev = $('Prepare writer').last().json;
const st = prev._state;
const w = $input.first().json || {};
const usable = !w.error && typeof w.text === 'string' && w.text.trim() !== '' && typeof w.voice_script === 'string' && w.voice_script.trim() !== '';
const done = (extra) => [{ json: { action: 'done', text: w.text, voice_script: w.voice_script, writer: w.writer || 'code_only',
  rewrites: st.attempt, route: st.s1.route || null, urgent: Boolean(st.s1.urgent), ...extra } }];

if (st.code_only) return usable ? done({}) : [{ json: { action: 'failed', reason: 'code_only writer returned nothing' } }];
if (!usable) return [{ json: { action: 'retry', _state: { ...st, attempt: st.attempt + 1, code_only: true, feedback: [] } } }];
return [{ json: { action: 'check', mode: 'final', text: w.text, voice_script: w.voice_script, facts: st.s1, _state: st, _w: w } }];
