"""Check the saved SW_History / SW_Lab+History runs against what must happen (Person 4's pieces, built by medo).
Reads eval/lab/runs/history/*.json only: no n8n, no model.   Usage: python eval/lab/check_history.py
"""
import json
import sys
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "runs" / "history"
fails = 0


def check(name, ok, detail=""):
    global fails
    fails += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'}  {name}{'' if ok or not detail else '  ' + str(detail)}")


def load(name):
    p = RUNS / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


db = load("history_db")
if db:
    r = {x["id"]: x["result"] for x in db}
    check("consent stored", r["H1-consent"] == {"mode": "consent", "ok": True})
    check("first report: saved, nothing to compare with", r["H2-first-report"]["saved"] and r["H2-first-report"]["rows_saved"] == 2 and r["H2-first-report"]["previous"] == {})
    p = r["H3-second-report"]["previous"]
    check("second report: previous values of both tests, from the first report", set(p) == {"potassium", "glucose"}
          and p["potassium"] == {"value_std": 4.6, "unit_std": "mmol/L", "date": "2026-08-12"} and p["glucose"]["unit_std"] == "mg/dL")
    check("a test with no earlier value has no previous (alt)", "alt" not in p and r["H3-second-report"]["rows_saved"] == 3)
    check("user without consent: nothing stored", r["H4-no-consent"]["saved"] is False and r["H4-no-consent"]["rows_saved"] == 0)
    check("/delete removes the user and both documents", r["H5-delete"] == {"mode": "delete", "deleted_user": True, "deleted_documents": 2})
    check("after /delete: nothing stored, no previous", r["H6-after-delete"]["saved"] is False and r["H6-after-delete"]["previous"] == {})
    check("/delete of a user with nothing: says so (0)", r["H7-delete-nobody"]["deleted_user"] is False and r["H7-delete-nobody"]["deleted_documents"] == 0)
    check("bad mode / bad hash / SQL-looking hash: clean error, nothing saved", all(r[k].get("error") == "bad_request" and r[k]["saved"] is False
          for k in ("H8-bad-mode", "H9-bad-hash", "H10-injection-in-fields")))
else:
    print("no runs/history/history_db.json (python eval/lab/run_lab_eval.py history_db)")

lh = load("lab_history")
if lh:
    t = lambda lab, key: next(x for x in lh[lab]["tests"] if x["test"] == key)
    check("consent ok", lh["consent"]["ok"] is True)
    check("report 1 (12 Aug, normal values): no trend, no explanation", all(x["previous"] is None and x["explanation"] == "" for x in lh["lab1"]["tests"]))
    pk = t("lab2", "potassium")
    check("report 2: critical potassium has the trend 4.6 mmol/L (12 Aug)", pk["status"] == "critical_high" and pk["previous"] == {"value": 4.6, "unit": "mmol/L", "date": "2026-08-12"} and lh["lab2"]["has_critical"] is True)
    gl = t("lab2", "glucose")
    check("report 2: glucose in mg/dL shows the 12 Aug value (printed in mmol/L then) converted: ~90 mg/dL", gl["previous"] and gl["previous"]["unit"] == "mg/dL"
          and 88 <= gl["previous"]["value"] <= 92 and gl["previous"]["date"] == "2026-08-12", gl["previous"])
    check("report 2: tests that were not in report 1 have no trend", all(x["previous"] is None for x in lh["lab2"]["tests"] if x["test"] not in ("potassium", "glucose")))
    abn = [x for x in lh["lab2"]["tests"] if x["status"] not in ("normal", "unknown")]
    check("report 2: every abnormal result has an explanation, no normal one has", all(bool(x["explanation"]) == (x["status"] not in ("normal", "unknown"))
          for x in lh["lab2"]["tests"]), [x["test"] for x in lh["lab2"]["tests"] if bool(x["explanation"]) != (x["status"] not in ("normal", "unknown"))])
    check("report 2: no explanation contains a digit", all(not any(c.isdigit() for c in x["explanation"]) for x in lh["lab2"]["tests"]))
    check("/delete through SW_History: 2 documents removed", lh["deleted"] == {"mode": "delete", "deleted_user": True, "deleted_documents": 2})
    check("report 3 after /delete: the old potassium is gone (no trend)", t("lab3", "potassium")["previous"] is None)
else:
    print("no runs/history/lab_history.json (python eval/lab/run_lab_eval.py lab_history)")

print("all passed" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
