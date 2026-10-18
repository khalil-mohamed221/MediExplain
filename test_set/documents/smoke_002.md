# Smoke Test 002 — Prescription with Interaction

## City Medical Center
**123 Health Avenue, Springfield | Tel: (555) 123-4567**

**Patient:** Jane Smith | **Age:** 58 | **Date:** 2026-10-20

**Physician:** Dr. Johnson | **License:** MD-22222

---

### Medications

| # | Drug Name | Dosage | Frequency | Route | Instructions |
|---|---|---|---|---|---|
| 1 | Lisinopril | 10mg | OD | Oral | Take in morning |
| 2 | Ibuprofen | 400mg | TID | Oral | Take with food |

---

**Refills:** 0 | **Pharmacy:** Walgreens | **Phone:** (555) 345-6789

**Diagnosis:** Hypertension, Pain

**Physician Signature:** _________________________ | **Date:** 2026-10-20

---

### Expected Output
- Drugs: Lisinopril 10mg OD, Ibuprofen 400mg TID
- **INTERACTION FLAG:** ACE inhibitor + NSAID — may reduce antihypertensive effect and increase renal impairment risk
