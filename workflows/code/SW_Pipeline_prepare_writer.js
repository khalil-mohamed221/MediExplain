// SW_Pipeline, Code node "Prepare writer" (Person 1): SW_Writer input = S1 + feedback (+ code_only). `_state` rides along so the
// next nodes can read it with $('Prepare writer').last(); the Writer ignores fields it does not know.
const st = $input.first().json._state;
const input = { ...st.s1, feedback: st.code_only ? [] : st.feedback };
if (st.code_only) input.code_only = true;
return [{ json: { ...input, _state: st } }];
