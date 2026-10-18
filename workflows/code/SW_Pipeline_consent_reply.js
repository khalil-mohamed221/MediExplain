// SW_Pipeline, Code node "Consent reply" (Person 1): the answer to /remember, from SW_History's answer (mode "consent").
const r = $input.first().json || {};
const ok = r.mode === 'consent' && r.ok === true;
return [{ json: {
  reply_html: ok
    ? 'Done. From now on I will keep the values of your lab reports (not the photos), so I can tell you what changed since last time. '
      + 'Reports you sent before are not saved. Send /delete whenever you want me to erase it all.'
    : 'Sorry, I could not save your choice just now. Nothing was changed. Please send /remember again in a moment.',
  outcome: ok ? 'remember' : 'remember_failed' } }];
