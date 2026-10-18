// SW_Pipeline, Code node "Safety pre input" (Person 1): SW_Safety mode "pre" takes the route and contract B or C as `facts`.
// Contract C has `tests`, contract B has `drugs`. If SW_Pharmacist or SW_Lab failed (their error item has neither),
// SW_Safety answers `error: "bad_input"` and the patient gets the "could not prepare" message, never an invented explanation.
const j = $input.first().json || {};
return [{ json: { mode: 'pre', route: Array.isArray(j.tests) ? 'lab_report' : 'prescription', facts: j } }];
