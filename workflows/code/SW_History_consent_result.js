// SW_History, Code node "Consent result": answer of mode "consent" (the database returned the user row).
const r = $input.first().json || {};
return [{ json: { mode: 'consent', ok: Boolean(r.user_hash) } }];
