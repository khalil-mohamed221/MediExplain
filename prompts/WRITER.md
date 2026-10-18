# Writer Prompt History

## WRITER-v1

- Agent / role: Writer
- Technique: role prompting, template prompting
- Settings: Gemini Flash, temperature 0.3

- Prompt:

Initial Writer prompt.

- Failure seen in v0: N/A
- Fix: Initial version
- Result: Testing started.


## WRITER-v2

- Failure seen in v1:

Input:

Critical potassium 6.8 mmol/L

Output:

Urgent warning appeared but there was no instruction to contact a doctor or pharmacist.

Why wrong:

Violation of R4.

- Fix:

Added:

"For every abnormal or critical result, explicitly tell the patient to contact a doctor or pharmacist."

- Result:

Retest successful.

Output included:

"Contact your doctor or pharmacist right away."


## WRITER-v3

- Failure seen in v2:

Input:

Ibuprofen prescription with FDA warning text.

Output:

Included:

- Do not take more than directed.
- Use the smallest dose that works.

Why wrong:

FDA dosage guidance leaked into the patient explanation.

Potential R3 and R6 issue.

- Fix:

Added:

- Repeat only the prescribed dose exactly as given.
- Do not generate additional dosing instructions.
- Do not include dosage recommendations from FDA labels.

- Result:

Retest successful.

Only the prescribed dosage was included.


## WRITER-v4

- Failure seen in v3:

Input:

Large FDA warning section.

Output:

Warning text was too long and difficult for patients.

Why wrong:

Violates readability goals and risks exceeding length limits.

- Fix:

Added:

- Summarize warnings in at most 1–2 short sentences.
- Use simple language suitable for a 12-year-old.

- Result:

Retest successful.

Warnings were summarized into short patient-friendly statements.


## WRITER-v5

- Failure seen in v4:

Output disclaimer varied between runs.

Examples:

"This information is for educational purposes only."

instead of the required wording.

Why wrong:

The project requires a consistent disclaimer.

- Fix:

Added:

Required disclaimer (exact text):

"This explanation is for information only and does not replace your doctor or pharmacist."

- Result:

Retest successful.

The required disclaimer appeared consistently.


## WRITER-v6

- Failure seen in v5:

Input:

{
  "name_on_doc":"Gliclazide",
  "generic":"gliclazide",
  "found_in_db":false
}

Output:

The response explained that details were unavailable but did not clearly state that the drug was absent from the database.

Why wrong:

Unknown-drug handling was unclear.

- Fix:

Added:

If found_in_db is false:

- Explicitly state:
  "This drug is not in our database."
- Do not provide purpose, side effects, warnings or usage information.
- Refer the patient to a doctor or pharmacist.

- Result:

Retest successful.

Output:

"This drug is not in our database.
Please talk to your doctor or pharmacist about Gliclazide."

No hallucinated facts were generated.