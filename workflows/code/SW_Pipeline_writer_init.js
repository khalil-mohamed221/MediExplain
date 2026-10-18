// SW_Pipeline, Code node "Writer start" (Person 1): the Safety <-> Writer loop (contracts/README.md section 8).
// State: s1 = the pre-check's answer; attempt = rewrites so far; feedback = the failed rules to fix; code_only = last resort.
return [{ json: { _state: { s1: $input.first().json, attempt: 0, feedback: [], code_only: false } } }];
