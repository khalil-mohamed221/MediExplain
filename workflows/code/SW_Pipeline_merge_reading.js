// SW_Pipeline, Code node "Route and reading" (Person 1): the Router's answer (contract R) plus the reading it was made from.
// An unknown route value is treated as "reject": the only way to a medicine or lab explanation is an explicit, exact route.
const r = $input.first().json || {};
const { second_read, ...reading } = $('Reading').first().json || {};
const req = $('Request').first().json || {};
const route = ['prescription', 'lab_report', 'confirm', 'reject'].includes(r.route) ? r.route : 'reject';
return [{ json: { route, reason: r.reason || null, ask_user: Array.isArray(r.ask_user) ? r.ask_user : [], reading,
  user_hash: req.user_hash, doc_date: req.doc_date } }];
