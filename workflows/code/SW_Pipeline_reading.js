// SW_Pipeline, Code node "Reading" (Person 1): the Reader's answer (contract A, with `second_read` for a lab report) goes to the
// Router unchanged. It is a separate node only so that later nodes can ask for "the reading" by one name whichever branch ran.
return [{ json: $input.first().json }];
