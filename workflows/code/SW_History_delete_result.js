// SW_History, Code node "Delete result": answer of mode "delete" (/delete in Telegram). The database returns how many
// rows it removed, so MAIN can say "nothing was stored" or "your data was deleted" truthfully.
const r = $input.first().json || {};
return [{ json: { mode: 'delete', deleted_user: Number(r.deleted_user) > 0, deleted_documents: Number(r.deleted_documents) || 0 } }];
