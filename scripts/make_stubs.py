"""Generate the 7 n8n stub sub-workflows from contracts/examples/*/expected_output*.json.

Owner: medo (Person 1).

Each stub = "When Executed by Another Workflow" trigger + one Code node that returns the
example output of its contract. Re-run this script after a contract example changes.

Usage:  python scripts/make_stubs.py
Output: workflows/stubs/<name>.json   (import in n8n: Workflows -> Import from file)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EX = ROOT / "contracts" / "examples"
OUT = ROOT / "workflows" / "stubs"


def load(rel):
    return json.loads((EX / rel).read_text(encoding="utf-8"))


def js(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False)


# --- Code node bodies -------------------------------------------------------------------
READER = f"""// STUB SW_Reader -> contract A. Owner: yassine (Person 2) replaces this workflow.
// Send {{"stub_variant": "lab"}} to get the lab-report example instead.
const prescription = {js(load("reader/expected_output.json"))};
const lab = {js(load("reader/expected_output_lab.json"))};
const variant = $json.stub_variant;
return [{{ json: variant === 'lab' ? lab : prescription }}];"""

ROUTER = f"""// STUB SW_Router -> contract R. Owner: medo (Person 1).
// Real rules (in code, not LLM): reject if legibility < 0.5 or nothing found;
// confirm if any confidence < 0.7; else prescription / lab_report.
const a = $json;
if (a.doc_type_guess === 'lab_report') {{
  return [{{ json: {{ route: 'lab_report', reason: 'Stub: lab report.', ask_user: [] }} }}];
}}
return [{{ json: {js(load("router/expected_output.json"))} }}];"""

PHARMACIST = f"""// STUB SW_Pharmacist -> contract B. Owner: ons (Person 3).
return [{{ json: {js(load("pharmacist/expected_output.json"))} }}];"""

LAB = f"""// STUB SW_Lab -> contract C. Owner: asma (Person 4); calls SW_History inside.
return [{{ json: {js(load("lab/expected_output.json"))} }}];"""

SAFETY = f"""// STUB SW_Safety -> S1 (mode 'pre') or S2 (mode 'final'). Owner: asma (Person 5).
// MAIN must send {{"mode": "pre"}} for the pre-check and {{"mode": "final"}} for the final check.
const s1 = {js(load("safety/expected_output_pre.json"))};
const s2 = {js(load("safety/expected_output_final.json"))};
return [{{ json: $json.mode === 'final' ? s2 : s1 }}];"""

WRITER = f"""// STUB SW_Writer -> contract W. Owner: asma (Person 5).
return [{{ json: {js(load("writer/expected_output.json"))} }}];"""

# 0.5 s of silence, 16 kHz mono 16-bit WAV, so Telegram "Send Audio" works with the stub.
VOICE = """// STUB SW_Voice -> binary audio in property 'audio'. Owner: yassine (Person 2).
const rate = 16000, ch = 1, bits = 16;
const pcm = Buffer.alloc(rate * 0.5 * ch * (bits / 8)); // silence
const h = Buffer.alloc(44);
h.write('RIFF', 0); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVE', 8);
h.write('fmt ', 12); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20);
h.writeUInt16LE(ch, 22); h.writeUInt32LE(rate, 24);
h.writeUInt32LE(rate * ch * bits / 8, 28); h.writeUInt16LE(ch * bits / 8, 32);
h.writeUInt16LE(bits, 34); h.write('data', 36); h.writeUInt32LE(pcm.length, 40);
const wav = Buffer.concat([h, pcm]);
return [{ json: {}, binary: { audio: { data: wav.toString('base64'), mimeType: 'audio/wav', fileName: 'reply.wav' } } }];"""

STUBS = {
    "SW_Reader": READER,
    "SW_Router": ROUTER,
    "SW_Pharmacist": PHARMACIST,
    "SW_Lab": LAB,
    "SW_Safety": SAFETY,
    "SW_Writer": WRITER,
    "SW_Voice": VOICE,
}


def workflow(name, code):
    trigger = "When Executed by Another Workflow"
    return {
        "name": name,
        "nodes": [
            {
                "parameters": {"inputSource": "passthrough"},
                "id": f"{name}-trigger",
                "name": trigger,
                "type": "n8n-nodes-base.executeWorkflowTrigger",
                "typeVersion": 1.1,
                "position": [0, 0],
            },
            {
                "parameters": {"jsCode": code},
                "id": f"{name}-stub",
                "name": "Stub output",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [260, 0],
            },
        ],
        "connections": {trigger: {"main": [[{"node": "Stub output", "type": "main", "index": 0}]]}},
        "settings": {"executionOrder": "v1"},
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, code in STUBS.items():
        (OUT / f"{name}.json").write_text(json.dumps(workflow(name, code), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        print("wrote", OUT / f"{name}.json")
