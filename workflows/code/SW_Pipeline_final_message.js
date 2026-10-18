// SW_Pipeline, Code node "Final message" (Person 1): the text for Telegram. The voice script is spoken by SW_Voice next.
const j = $input.first().json;
return [{ json: { reply_html: j.text, voice_script: j.voice_script, outcome: 'explained', route: j.route, writer: j.writer,
  rewrites: j.rewrites, urgent: j.urgent } }];
