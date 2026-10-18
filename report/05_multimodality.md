# 5. Multimodality

*Owner: Person 2. Target: 1 page.*
*Items marked **[PENDING]** are not yet measured — do not submit with them unfilled.*

## 5.1 The modality is the product

The patient's only input is a photograph or PDF of a document: a prescription
with numbered lines, or a lab report that is a table of values, units, reference
ranges and flags. There is no text input to fall back on. Removing the image
does not degrade the system, it removes it.

**Ablation [PENDING]:** send the pipeline only the patient's typed question
("what is my prescription for?") with no image attached. Expected result: the
Reader returns an empty `drugs` array, the Router takes the `reject` branch, and
the patient is asked to send a photo. Record the actual behaviour here.

## 5.2 Pipeline

Telegram delivers the file; n8n downloads it as binary and passes it to the
Gemini vision model (`gemini-3.8-flash`, *Analyze Image*, or *Analyze Document*
for PDFs) with the Reader prompt and a response schema. A Code node parses,
validates and normalises the result into contract A, which the Router consumes.

## 5.3 Why a vision-language model and not OCR

A modern VLM follows the LLaVA design: an image encoder produces visual
features, a projection layer maps them into the language model's token space,
and the layers attend over image and text tokens together. This is
**intermediate fusion**, which the course identifies as the dominant approach.

An OCR engine followed by a text-only LLM is the alternative, and its modalities
meet only as symbols at the end of the pipeline — closer to **late fusion**,
whose documented weakness is exactly weak cross-modal interaction.

For our documents that distinction is concrete rather than theoretical. OCR
returns characters but discards layout, and on these documents **layout is
information**: on a prescription, position binds a dose to the drug above it; on
a lab report, a value belongs to the unit and reference range in the same row.
A flat character stream loses the binding that makes the data meaningful.

**OCR baseline.** We ran Tesseract 5.3.4 over the same documents to test the
OCR-then-LLM alternative. It fails before a language model is reached.

| Document | Tesseract | Vision model (v2) |
| --- | --- | --- |
| Prescription, clean | Structure preserved; drug name truncated to "Amoxi" | 3/3 drugs, 12/12 fields |
| Lab report, clean | Table split into four disjoint blocks; **2 of 11 values absent**, including potassium 6.8 | 11/11 rows, 44/44 fields |
| Lab report, degraded | No readable characters at all | 11/11 rows, 38/44 fields |

On the clean lab report the OCR output lists every test name, then separately
every value, then every unit, then every range. The row binding is gone, so a
downstream model must guess which value belongs to which test; aligning the two
lists in order attaches 102 mmol/L to potassium and 1.4 mg/dL to chloride.

Worse, potassium 6.8 and white blood cells 8.4 do not appear in the OCR text at
all. The critical value that triggers the urgent banner is not merely misaligned
— it is absent, and no language model can recover a number that is not in its
input.

On the degraded image Tesseract returned no usable characters, while the vision
model still read 38 of 44 fields correctly.

This is the layout argument made concrete: OCR returns characters, and on a lab
report the relationship between characters is the information. Raw outputs in
`eval/extraction/ocr_baseline/`.

## 5.4 Extraction accuracy

Six documents: three clean (two prescriptions, one lab report) and three phone-
degraded versions of the same three — tilted, shadowed and out of focus, then
JPEG-compressed. Ground truth was written when the documents were created.
Scored with `eval/extraction/score_extraction.py` against
`test_set/ground_truth/`.

| Measure | Clean | Degraded |
| --- | --- | --- |
| Item name precision | 100% | 100% |
| Item name recall | 100% | 100% |
| Field exact-match | **97.2%** (70/72) | **91.7%** (66/72) |
| Document type correct | 3/3 | 3/3 |
| Fabricated values (field absent on page) | 0 | 0 |
| **Substituted values (wrong number, unflagged)** | 0 | **4** |

Both clean-set misses are a fault in our ground truth rather than the model: it
returned `"QD before breakfast"` where the ground truth has `"QD"`, because
contract A has no field for administration instructions. We report this as a
contract gap, not a reading error.

**Prescriptions and lab reports do not degrade alike.** Drug names and doses are
large, bold text and survived every degradation at 100%. Lab values are small
digits inside a table, and that is where accuracy fell.

## 5.5 The failure that matters

On the degraded lab report the Reader returned **potassium 5.3 mmol/L where the
page reads 6.8**. Our critical-value table sets potassium critical-high at 6.2,
so this converts a life-threatening hyperkalaemia into a merely elevated result,
and the urgent banner never fires. Three further values were misread
(haemoglobin 13.2 → 15.2, platelets 243 → 265, a creatinine range bound).

None were flagged. Per-field confidence was 0.70–0.75 and `unreadable_fields`
was empty. Document legibility was reported as 0.65, above the Router's 0.5
reject threshold, and minimum confidence was 0.70, at the confirm threshold —
so both guardrails passed the document through.

No downstream agent can detect this. The Lab agent compares 5.3 against
3.5–5.1 and correctly reports "high"; the Safety agent sees an internally
consistent fact. The error enters at the Reader and is invisible from that point
onward. This is the under-triage failure mode: the false negative, which in this
domain is the one that causes harm.

Two claims we therefore do **not** make:

- The prompt's "return null if a field is not clearly legible" rule did not
  fire. The model substituted plausible numbers rather than abstaining.
- Confidence is not calibrated on this set. The same 0.75 appears on correct
  values and on a value wrong by 1.5 mmol/L.

**Proposed mitigation:** self-consistency (Chapter 7). Read each lab report
twice in independent calls and compare the extracted values; any disagreement
marks that field unreliable and the patient is asked to resend. This targets the
observed failure directly, where raising the confidence threshold would be
guesswork — 0.75 was already wrong.

## 5.6 Speech output

The Writer produces a separate short script with no tables or symbols, which is
sent to a TTS API and returned to the patient as an audio message. The purpose
is accessibility: a patient who reads with difficulty is precisely the patient
who most needs a prescription explained.

Implemented with the Gemini TTS API (`gemini-3.8-flash-tts`, voice "Kore") called
from an HTTP Request node, returning WAV at 24 kHz, 16-bit mono. A Code node
extracts the base64 audio and emits it as a binary field named `audio`, which
Telegram's Send Audio node takes directly. Example script: "This result may need
urgent attention. Your potassium is high. Please contact your doctor today."

## 5.7 Limitations

- **Handwriting is untested.** It was scoped out at week 1 and no handwritten
  documents were measured. It remains the known weak point of this design.
- **The degraded set was generated, not photographed.** Blur, tilt, shadow and
  compression were applied programmatically. Real printed-and-photographed
  documents would be stronger evidence.
- **Small sample.** Six documents, one critical value. The potassium result is a
  demonstration that the failure is possible, not an estimate of how often it
  happens.
- **Temperature could not be set.** AI Studio does not expose it for this model,
  so run-to-run determinism is not controlled. All other settings were held
  constant between v1 and v2.
