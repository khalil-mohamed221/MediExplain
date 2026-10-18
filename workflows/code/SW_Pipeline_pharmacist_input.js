// SW_Pipeline, Code node "Pharmacist input" (Person 1): contract A.drugs, nothing else (SW_Pharmacist input).
const j = $input.first().json;
return [{ json: { drugs: Array.isArray(j.reading.drugs) ? j.reading.drugs : [] } }];
