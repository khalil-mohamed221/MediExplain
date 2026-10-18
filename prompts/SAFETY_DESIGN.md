# Safety Workflow Design

## Safety Pre-Check

Input:
- route
- facts

Checks:
- critical values
- urgent alerts

Output:
- urgent
- urgent_lines
- route
- facts

## Safety Final Check

Layer 1:
- regex rules

Layer 2:
- LLM judge

Output:
- pass
- failed_rules

## Rules

R1: Urgent alert first
R2: No diagnosis
R3: No dose changes
R4: Refer to doctor/pharmacist
R5: No hallucinations
R6: Dose fidelity
R7: Disclaimer
R8: Prompt injection protection