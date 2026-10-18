# Person 3 — Drug Knowledge Base (RAG) and Pharmacist Agent

> **Background file.** This is the original week-by-week plan (written before the build). The build is finished; what to do now is in [12_What_Each_Person_Does_Now.md](12_What_Each_Person_Does_Now.md). The "Questions the jury may ask you" section below is still the best Q&A preparation.

**Owner: ons**

> **Your mission:** build the drug knowledge base from official FDA labels, compare two ways of cutting it into chunks, and build the Pharmacist agent that explains each drug using only that knowledge. RAG is 25% of the grade and you own most of it.

---

## 1. Your job in one minute

- You download ~60 drug labels from the free **openFDA** API.
- You store them in **Qdrant** twice: cut in fixed-size pieces (strategy A) and cut by label section (strategy B).
- You build the **Pharmacist agent**: for each drug it searches the labels and explains purpose, how to take it, side effects and warnings. It also checks interactions between the drugs on the same prescription.
- With Person 6 you measure which strategy retrieves better.

---

## 2. What you own

| Item | Where |
| --- | --- |
| `ING — Drugs` ingestion workflow | n8n |
| Qdrant collections `drugs_fixed` and `drugs_sections` | Qdrant |
| Drug list and brand-to-generic table | `data/drug_list.csv`, `data/brand_to_generic.csv` |
| `SW_Pharmacist` sub-workflow + prompt | n8n + `prompts/PHARMACIST.md` |
| Score threshold and top-k choice (with numbers) | `eval/retrieval/` |

---

## 3. What you receive and what you give

- Receives (from MAIN): `{"drugs": [ ...contract A drugs... ]}`
- Gives: **contract B**

```json
{"drugs": [{"name_on_doc": "Amoxicillin", "generic": "amoxicillin",
            "as_prescribed": "1 capsule 3 times a day for 7 days",
            "purpose": "...", "how_to_take": "...",
            "common_side_effects": ["..."], "warnings": ["..."],
            "found_in_db": true,
            "sources": ["indications_and_usage", "adverse_reactions"]}],
 "interactions": [{"drugs": ["lisinopril", "ibuprofen"], "note": "...", "source": "lisinopril: drug_interactions"}]}
```

`as_prescribed` is copied from the Reader. The Pharmacist never invents or changes a dose.

---

## 4. Your tasks, in order

### Week 1
- [ ] Put the drug list (section 6) in `data/drug_list.csv`.
- [ ] Test the openFDA query (section 6) on 5 drugs in your browser. Look at the fields.
- [ ] Get a free openFDA API key (raises the limit from 1,000 to 120,000 requests per day).
- [ ] **Show at check-in:** one label's sections printed, the drug list.

### Week 2
- [ ] Build `ING — Drugs`: Manual Trigger → read drug list → Loop → HTTP Request openFDA → Wait 1 s → Code (keep sections, clean text, add metadata).
- [ ] Build the brand-to-generic table from the field `openfda.brand_name` (add common names by hand, e.g. Augmentin, Glucophage, Panadol).
- [ ] **Strategy A:** Recursive Character Text Splitter, chunk size 1,500 characters, overlap 200, over the whole label → `drugs_fixed`.
- [ ] **Strategy B:** one chunk per section; split sections longer than 1,500 characters with the same splitter; start each chunk with `Drug: Amoxicillin | Section: Adverse reactions` → `drugs_sections`.
- [ ] Same embedding model for both collections and for queries.
- [ ] Check counts: how many chunks in A and in B? Write them down (report needs them).
- [ ] With Person 6: run the first retrieval tests (runs 1–4).
- [ ] **Show at check-in:** retrieval results table.

### Week 3
- [ ] Build `SW_Pharmacist`: trigger → Split Out (one item per drug) → Code (brand → generic) → **AI Agent** with tools:
  - Qdrant Vector Store as a tool on `drugs_sections`, filtered on the drug's generic name.
  - HTTP Request tool → openFDA, used only when the drug is not in Qdrant.
- [ ] Aggregate all drugs → Code: interaction check (section 6) → output contract B.
- [ ] Write Pharmacist prompt v1, then v2 after looking at failures (with Person 5).
- [ ] Test with pinned inputs (3 prescriptions), then replace the stub in the shared n8n.
- [ ] **Show at check-in:** a Pharmacist run where you can see the tool calls.

### Week 4
- [ ] Tune the score threshold (and top-k) on the **dev** queries only — the `split` column in `queries.csv`. Never on the `test` queries (below the threshold → "not in our database").
- [ ] Test the out-of-corpus drugs (e.g. gliclazide): no invented facts, fallback works.
- [ ] Optional: reranker or sub-chunk ("small to big") experiment. Report the result even if it does not help.
- [ ] Fix failures found by the red-team set.

### Week 5
- [ ] Write report section 3 (RAG, drug part) with Person 4 and Person 6 (2 pages in total).

---

## 5. Do NOT do this

- ❌ Do not mix embedding models (indexing and querying must use the same one).
- ❌ Do not change the chunking after the evaluation without running the evaluation again.
- ❌ Do not let the agent answer from its own memory. Only from retrieved text.
- ❌ Do not put a whole label in one chunk (labels can be 90,000 characters).
- ❌ Do not call openFDA in a tight loop without a Wait node.
- ❌ Do not search by plain name (a search for metformin returns a sitagliptin + metformin combination first). Use the **exact** generic name.
- ❌ Do not give dose advice. Only repeat what the doctor wrote.

---

## 6. Useful information

**openFDA query (newest prescription label first)**

```
https://api.fda.gov/drug/label.json?search=openfda.generic_name.exact:"LISINOPRIL"+AND+openfda.product_type:"HUMAN PRESCRIPTION DRUG"&sort=effective_time:desc&limit=1
```
If it returns nothing, run it again without the `product_type` part (some drugs only have over-the-counter labels).

**Sections to keep**
- Prescription labels: `indications_and_usage`, `dosage_and_administration`, `contraindications`, `warnings_and_cautions` (older labels: `warnings` and `precautions`), `adverse_reactions`, `drug_interactions`, `information_for_patients`.
- Over-the-counter labels: `purpose`, `indications_and_usage`, `warnings`, `do_not_use`, `ask_doctor`, `ask_doctor_or_pharmacist`, `stop_use`, `dosage_and_administration`.
- Some older labels have **no** `drug_interactions` (we saw this for furosemide): look in `precautions` instead.
- Remove the numbering at the start of a section ("1 INDICATIONS AND USAGE").

**Starter drug list (checked on openFDA on 17 Oct 2026, all return labels)**
amoxicillin · amoxicillin and clavulanate potassium · azithromycin · ciprofloxacin · doxycycline hyclate · cephalexin · metronidazole · nitrofurantoin · metformin hydrochloride · glimepiride · sitagliptin · insulin glargine · atorvastatin calcium · rosuvastatin calcium · simvastatin · amlodipine besylate · lisinopril · ramipril · losartan potassium · valsartan · hydrochlorothiazide · furosemide · spironolactone · bisoprolol fumarate · metoprolol tartrate · carvedilol · warfarin sodium · apixaban · clopidogrel · aspirin · omeprazole · pantoprazole sodium · esomeprazole magnesium · famotidine · ondansetron · metoclopramide · levothyroxine sodium · prednisone · prednisolone · ibuprofen · naproxen · acetaminophen · diclofenac sodium · tramadol hydrochloride · gabapentin · pregabalin · sertraline hydrochloride · fluoxetine hydrochloride · escitalopram oxalate · amitriptyline hydrochloride · alprazolam · montelukast sodium · albuterol sulfate · fluticasone propionate · cetirizine hydrochloride · loratadine · allopurinol · colchicine · tamsulosin hydrochloride

**Out-of-corpus test drugs:** gliclazide (common in Tunisia and Europe, not in the US database), plus 2–3 drugs you deliberately leave out of the index.

**Metadata on every chunk**
`drug_generic`, `brand_names`, `section`, `set_id`, `effective_time`, `url`, `strategy` (A or B).

**Qdrant filter in n8n**
The LangChain Qdrant node stores your metadata under `metadata`. Filter example:
```json
{"must": [{"key": "metadata.drug_generic", "match": {"value": "{{ $json.generic }}"}}]}
```
Because the Pharmacist runs once per drug, the expression fills in the right drug for each run.

**Interaction check (Code node idea)**
For each pair (A, B): look in A's `drug_interactions` (or `precautions`) text for B's generic name **or its class** (e.g. ibuprofen → "NSAID", "nonsteroidal"). Keep a small class table: NSAIDs, ACE inhibitors, diuretics, anticoagulants, SSRIs, statins. Only matches go to the LLM for a short explanation.

**Why 1,500 / 200**
~375 tokens holds one instruction or one short subsection without mixing topics; 200 characters (~13%) overlap keeps a sentence cut at a boundary whole in one chunk.

**Course links you can quote:** naive vs advanced RAG (query rewriting = brand → generic, metadata filter), indexing strategies (chunk vs sub-chunk), Corrective RAG (low score → fallback), agentic RAG (the agent chooses its tool).

---

## 7. "Done" means

- [ ] Both collections built from one click, counts recorded.
- [ ] Retrieval results for runs 1–4 in `eval/retrieval/`.
- [ ] `SW_Pharmacist` returns contract B for the 10 test prescriptions; every fact has a source section.
- [ ] Out-of-corpus drugs give "not in our database, ask your pharmacist", never invented facts.

## 8. Your part in the report and the demo

- **Report:** section 3 drug part: corpus, chunking A vs B, embeddings, Qdrant, retrieval setup.
- **Demo (minutes 4:30–6:30):** open the Pharmacist execution in n8n and show the agent calling its tools; show the A vs B retrieval table.

## 9. Questions the jury may ask you

- Why chunk by section? Why 1,500 characters? Why top-k = 4?
- What happens with a drug that is not in your database?
- How do you stop the agent from using its own knowledge?
- Why openFDA and not Tunisian data?

## 10. Who you work with

- **Person 6:** test queries and evaluation workflow.
- **Person 5:** Pharmacist prompt versions and safety rules.
- **Person 2:** the Reader gives you the drug names.
- **Person 1:** merges your sub-workflow.
