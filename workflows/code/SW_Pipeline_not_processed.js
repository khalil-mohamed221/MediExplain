// SW_Pipeline, Code node "Not processed reply" (Person 1): fixed messages for route "reject" and "confirm" (no model).
// Input: the Router's answer plus the Reader's reading (`reading`). The text of the document is escaped before it goes
// into the message (Telegram parses HTML), shortened, and capped.
const j = $input.first().json || {};
const a = j.reading || {};
const esc = (s) => String(s).replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\s+/g, ' ').trim().slice(0, 40);
const GOOD_PHOTO = 'Please send a clearer photo: the whole page, good light, no shadows, held flat. A PDF works too.';
let text, outcome;
if (j.route === 'confirm') {
  const asks = (Array.isArray(j.ask_user) ? j.ask_user : []).map(esc).filter(Boolean);
  const shown = asks.slice(0, 8).map((x) => `• ${x}`).join('\n');
  text = 'I am not sure I read some parts correctly, and with medicines and lab results I would rather not guess.'
    + (shown ? `\n\nPlease check:\n${shown}${asks.length > 8 ? '\n• ...' : ''}` : '')
    + `\n\n${GOOD_PHOTO}`;
  outcome = 'confirm';
} else if (a.error) {
  text = 'I could not read your document right now. Please try again in a few minutes, or send a clearer photo.';
  outcome = 'reject_reader_error';
} else if (a.doc_type_guess === 'other') {
  text = 'This does not look like a prescription or a lab report, so I cannot explain it. Please send a photo or a PDF of one.';
  outcome = 'reject_not_medical';
} else {
  text = `I could not read this document well enough to explain it safely.\n\n${GOOD_PHOTO}`;
  outcome = 'reject';
}
return [{ json: { reply_html: text, outcome, route: j.route || null } }];
