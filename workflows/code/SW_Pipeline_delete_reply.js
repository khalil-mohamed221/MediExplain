// SW_Pipeline, Code node "Delete reply" (Person 1): the answer to /delete. It tells the truth from the database's own count.
const r = $input.first().json || {};
let text, outcome;
if (r.mode !== 'delete' || typeof r.deleted_documents !== 'number') {
  text = 'Sorry, I could not delete your data just now. Nothing was changed. Please send /delete again in a moment.';
  outcome = 'delete_failed';
} else if (r.deleted_documents > 0) {
  const n = r.deleted_documents;
  text = `Done. I deleted your saved lab results (${n} report${n === 1 ? '' : 's'}) and your choice to keep them. I now store nothing about you.`;
  outcome = 'delete';
} else if (r.deleted_user) {
  text = 'Done. You had no saved lab results, and I removed your choice to keep them. I now store nothing about you.';
  outcome = 'delete';
} else {
  text = 'I had nothing stored about you, so there was nothing to delete.';
  outcome = 'delete_nothing';
}
return [{ json: { reply_html: text, outcome } }];
