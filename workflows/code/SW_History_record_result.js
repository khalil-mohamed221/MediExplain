// SW_History, Code node "Record result": answer of mode "record".
// "Save results" returns document_id = null (and rows_saved 0) when the user has not given consent: nothing is stored.
const previous = $('Collect previous').first().json.previous || {};
const r = $input.first().json || {};
const id = r.document_id === null || r.document_id === undefined ? null : Number(r.document_id);
return [{ json: { mode: 'record', saved: id !== null, document_id: id, rows_saved: Number(r.rows_saved) || 0, previous } }];
