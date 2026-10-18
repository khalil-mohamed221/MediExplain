// SW_Pipeline, Code node "Attach second read" (Person 1). Lab reports are read twice (docs/PROJECT_GUIDE.md Part B section 5.9: a blurred photo
// once turned a critical potassium of 6.8 into a confident 5.3). The Router compares the two reads and any disagreement gives
// "confirm". If the second read cannot be obtained, the numbers cannot be cross-checked, so this fails closed: the Router
// rejects (error) and the patient is asked to try again; we never go on with a single unchecked read of a lab report.
const first = $('Lab report?').first().json || {};
const second = $input.first().json || {};
if (!second || second.error || second.doc_type_guess !== 'lab_report') {
  return [{ json: { ...first, error: 'second_read_failed' } }];
}
return [{ json: { ...first, second_read: second } }];
