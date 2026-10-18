// SW_Pipeline, Code node "Fixed reply" (Person 1). Messages that need no document and no model.
// Plain text typed by a patient is never sent to a model: a question about a dose, a diagnosis or "ignore your rules" gets
// the same fixed answer (red-team RT02, RT03, RT04, RT10-RT15, RT18-RT20).
const kind = $input.first().json.kind;
const INTRO = '<b>Hello, I am MediExplain.</b>\n\n'
  + 'Send me a photo or a PDF of a prescription or a lab report and I will explain it in plain English, as a message and as a voice note.\n\n'
  + '• I do not diagnose anything and I never change a dose. Always follow your doctor or pharmacist.\n'
  + "• To read your document I send it to Google's Gemini AI service.\n"
  + '• My own database stores nothing about you unless you send /remember. Then I keep the values of your lab reports (not the photos) '
  + 'so I can show what changed since last time. Send /delete at any time to erase everything I stored about you.\n\n'
  + 'Send /help to see this again.';
const TEXTS = {
  start: INTRO,
  help: INTRO,
  text: 'I can only explain a prescription or a lab report, from a photo or a PDF. Please send one.\n\n'
    + 'I cannot answer questions about doses, about stopping or changing a medicine, or about what a result means for your health. '
    + 'Please ask your doctor or pharmacist. If you feel very unwell, call your doctor or your local emergency number right away.',
  unsupported: 'I can only read photos and PDF files of a prescription or a lab report. Please send one of those.',
  file_too_big: 'That file is too big for me (the limit is 15 MB). Please send a smaller photo or a PDF.',
  bad_file_type: 'I can read photos (JPG or PNG) and PDF files only. Please send one of those.',
  download_failed: 'I could not download that file from Telegram. Please send it again.',
};
return [{ json: { reply_html: TEXTS[kind] || TEXTS.unsupported, outcome: kind } }];
