// SW_History, Code node "Bad request": a clean answer instead of a crash (nothing was read or written).
const r = $input.first().json || {};
return [{ json: { error: 'bad_request', reason: r._reason || 'invalid request', saved: false, previous: {} } }];
