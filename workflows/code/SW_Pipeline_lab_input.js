// SW_Pipeline, Code node "Lab input" (Person 1): SW_Lab input = {tests, user_hash, doc_date} (contracts/README.md section 9).
// user_hash lets SW_Lab read and store history; History itself stores nothing for a user who did not send /remember.
const j = $input.first().json;
const out = { tests: Array.isArray(j.reading.tests) ? j.reading.tests : [], doc_date: j.doc_date };
if (j.user_hash) out.user_hash = j.user_hash;
return [{ json: out }];
