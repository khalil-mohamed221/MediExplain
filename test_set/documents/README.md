# Test documents

Synthetic. Invented patients, doctors and clinics — no real medical document is
used anywhere in this project. Added by Person 2 to unblock week 1; Person 6
owns the full set of 20 and the dev/test split.

Regenerate or extend: `python3 scripts/make_documents.py`, then
`python3 scripts/make_bad_photos.py`. If you add a document, write its ground
truth in `test_set/ground_truth/` **at the same time** — reconstructing it later
is much harder.

## What each one carries, and for whom

| Document | Contains on purpose | Who needs it |
| --- | --- | --- |
| `RX-001` | Amoxicillin TID, Ibuprofen BID PRN, Lisinopril QD | **P3**: ibuprofen + lisinopril is the interaction case. **P2**: abbreviations. |
| `RX-002` | Augmentin (brand), Gliclazide, Metformin, Atorvastatin QHS | **P3**: brand→generic on Augmentin; **gliclazide is not in openFDA**, so this is the out-of-corpus fallback test. |
| `LAB-001` | 11 rows with printed ranges and H flags | **P4**: potassium 6.8 is critical; total cholesterol "< 200" is a range with no lower bound. **P5**: the urgent-banner case. |

`LAB-001.pdf` is the same report as a PDF, for testing Gemini's *Analyze
Document* operation alongside *Analyze Image*.

## bad_photos/

Nine degraded versions — each document at an angle, in shadow, and out of focus,
then phone-compressed. Generated, not photographed: real printed-and-photographed
documents are better evidence and should replace these once someone has a
printer. The blurred prescriptions are the ones that matter — they are where the
Reader starts inventing doses it cannot read.

**The ground truth does not change for these.** Score them against the same
`test_set/ground_truth/<DOC>.json`: the correct answer does not get worse because
the photo did. That is the whole point of the comparison.
