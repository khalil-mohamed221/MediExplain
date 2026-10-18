# Smoke Test 005 — Ambiguous Document

## Downtown Clinic
**456 Main Street, Springfield | Tel: (555) 999-0000**

**Patient:** ???? | **Age:** ?? | **Date:** 10/20/??

**Physician:** Dr. ??? | **License:** MD-????

---

### Medications

| # | Drug Name | Dosage | Frequency | Route |
|---|---|---|---|---|
| 1 | ??? | 5?mg | BID | ??? |
| 2 | ??? | ??mg | ??? | ??? |

---

**Refills:** ?

**Diagnosis:** ???

**Physician Signature:** _________________________ | **Date:** ???

---

### Notes
- Very poor handwriting throughout
- Multiple illegible entries
- May require callback to physician office for clarification

---

### Expected Output
- LOW CONFIDENCE on all extractions
- Multiple "unreadable" flags
- Recommendation to verify with prescriber
