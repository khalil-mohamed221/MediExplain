// SW_Pipeline, Code node "Reply with voice" (Person 1): the text reply plus the voice note when SW_Voice produced one.
// A failed voice step (quota, timeout) never loses the text: the patient still gets the explanation.
const base = $('Final message').first().json;
const v = $input.first();
const audio = v.binary && v.binary.audio ? v.binary.audio : null;
const out = { json: { ...base, has_audio: Boolean(audio) } };
if (audio) out.binary = { audio };
return [out];
