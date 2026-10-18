# Router Prompt History

## ROUTER-v1

- Agent / role: Router
- Technique: zero-shot classification
- Settings: Gemini Flash, temperature 0
- Prompt:

Classify the document.

Possible outputs:
- prescription
- lab_report
- confirm
- reject

Reject if:
- unreadable
- unrelated

Confirm if:
- important fields have confidence below 0.7

Return JSON only.

- Failure seen in v0: N/A
- Fix: Initial version
- Result: Pending