# Contracts

Frozen input/output shapes for the lab workflow.

## Contract A — input to SW_Lab

```json
{"tests": [{"name": "K", "value": 6.8, "unit": "mmol/L",
            "ref_low": 3.5, "ref_high": 5.1}],
 "user_hash": "abc123", "doc_date": "2026-10-18"}
```

## Contract C — output from SW_Lab

```json
{"tests": [{"name_on_doc": "K", "test": "potassium", "value": 6.8,
            "unit": "mmol/L", "ref_low": 3.5, "ref_high": 5.1,
            "status": "critical_high", "explanation": "...",
            "previous": {"value": 4.6, "unit": "mmol/L", "date": "2026-08-12"}}],
 "has_critical": true}
```

Status values: `low`, `normal`, `high`, `critical_low`, `critical_high`, `unknown`
