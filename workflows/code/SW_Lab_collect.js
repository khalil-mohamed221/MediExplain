// SW_Lab, Code node "Collect explanations": the agent answers come back in the order of "Pick abnormal".
// Guards (code, not prompt): an explanation never contains a digit (MedlinePlus pages quote ranges that differ from
// the lab's printed range, and numbers belong to code), is cut to 3 sentences, and a failed agent leaves it empty
// (the Writer then prints the value and the range without an explanation).
const picked = $('Pick abnormal').all().map((i) => i.json);
const answers = $input.all().map((i) => i.json);
const explanations = {};
const agent_failed = [];
picked.forEach((p, i) => {
  const a = answers[i] || {};
  const out = a.output && typeof a.output === 'object' ? a.output : null;
  const raw = out && out.found !== false && typeof out.explanation === 'string' ? out.explanation : '';
  const sentences = raw.replace(/\s+/g, ' ').trim().split(/(?<=[.!?])\s+/).filter((s) => s && !/\d/.test(s)).slice(0, 3);
  if (sentences.length) explanations[p.test] = sentences.join(' ');
  else agent_failed.push(p.test);
});
return [{ json: { explanations, agent_failed } }];
