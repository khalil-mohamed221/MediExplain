// ING — Lab guides: Code node ("Run Once for Each Item"). Owner: Person 4.
// Flow: Manual Trigger -> read data/lab_tests.csv (one item per test) -> Loop -> HTTP Request
// GET {{$json.medlineplus_url}} (response format: Text, put in field `data`) -> Wait 1 s -> THIS
// -> Default Data Loader (text = `text`, metadata = test_name, section, heading, url)
// -> Embeddings -> Qdrant Vector Store (insert) collection `lab_guides`.
// The HTTP node must keep `test` and `medlineplus_url` on the item (Options -> Include input fields).
// Same logic as scripts/lab/build_lab_corpus.py (sections: used_for, why_needed, results_meaning, other_info).

const KEEP = [ // specific patterns before the generic "what is"
  [/^what (is|are) (it|they) used for/, 'used_for'],
  [/^why do i need/, 'why_needed'],
  [/^what do the results mean/, 'results_meaning'],
  [/^is there anything else i (need to|should) know/, 'other_info'],
  [/^what (is|are) /, 'what_is'],
];

const ENTITIES = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'", '&nbsp;': ' ', '&rsquo;': "'", '&lsquo;': "'", '&ldquo;': '"', '&rdquo;': '"', '&ndash;': '-', '&mdash;': '-' };

function clean(fragment) {
  let t = fragment.replace(/<li[^>]*>/g, '\n- ').replace(/<\/p>|<br\s*\/?>/g, '\n').replace(/<[^>]+>/g, '');
  t = t.replace(/&[a-z#0-9]+;/gi, (e) => ENTITIES[e] ?? ' ').replace(/�| /g, ' ');
  return t.replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
}

const sectionKey = (heading) => (KEEP.find(([re]) => re.test(heading.toLowerCase())) || [])[1] || null;

const test = $json.test;
const url = $json.medlineplus_url;
const raw = String($json.data ?? '');
const title = clean((raw.match(/<h1[^>]*>([\s\S]*?)<\/h1>/) || [, test])[1]);

const found = {};
for (const m of raw.matchAll(/<div class="mp-content">\s*<h2>([\s\S]*?)<\/h2>([\s\S]*?)<\/div>\s*<\/section>/g)) {
  const heading = clean(m[1]);
  const key = sectionKey(heading);
  if (key) found[key] = [heading, clean(m[2])];
}
// "What is …?" defines the substance; merge it into used_for (not a section id of its own).
if (found.what_is && found.used_for) {
  const whatBody = found.what_is[1].replace(/\n?Other names?:[\s\S]*/, '').trim();
  found.used_for = [found.used_for[0], `${whatBody}\n${found.used_for[1]}`];
}
delete found.what_is;

const out = Object.entries(found).map(([section, [heading, body]]) => ({
  json: { test_name: test, section, heading, page_title: title, url, text: `Test: ${title} | Section: ${heading}\n${body}` },
}));
if (!out.length) throw new Error(`No sections found for ${test} (${url}) — page layout changed?`);
return out;
