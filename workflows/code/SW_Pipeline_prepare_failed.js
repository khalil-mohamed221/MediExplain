// SW_Pipeline, Code node "Could not prepare" (Person 1): the Pharmacist, the Lab or the Safety pre-check gave no usable facts, or
// the Writer returned nothing even without the model. We say so; we never send a guess.
return [{ json: { reply_html: 'I could not prepare a safe explanation for this document right now. Nothing was saved. '
  + 'Please try again in a few minutes, or ask your pharmacist or doctor.', outcome: 'prepare_failed' } }];
