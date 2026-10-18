"""Clean the raw openFDA labels into the 7 section ids of data/README.md (Person 3, step 2).

Also writes data/brand_to_generic.csv and fills the brand_names column of data/drug_list.csv.

Section mapping (prescription and over-the-counter labels -> data/README.md section ids):
  indications_and_usage      <- purpose (OTC) + indications_and_usage
  dosage_and_administration  <- dosage_and_administration
  contraindications          <- contraindications + do_not_use (OTC)
  warnings_and_cautions      <- boxed_warning + warnings_and_cautions (newer labels) or warnings + precautions
                                (older labels) + ask_doctor, stop_use, when_using, pregnancy_or_breast_feeding (OTC)
  adverse_reactions          <- adverse_reactions
  drug_interactions          <- drug_interactions; else ask_doctor_or_pharmacist (OTC);
                                else the "Drug Interactions" part of precautions (older labels, e.g. furosemide)
  information_for_patients   <- information_for_patients
Dropped on purpose: pharmacology, pharmacokinetics, clinical studies, toxicology, how supplied... (not for patients).

Usage:  python scripts/pharmacist/build_dataset.py
Output: data/drugs_processed/<drug_key with _>.json, data/brand_to_generic.csv, data/drug_list.csv (brand_names)
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "drugs_raw"
OUT = ROOT / "data" / "drugs_processed"

MAPPING = {
    "indications_and_usage": ["purpose", "indications_and_usage"],
    "dosage_and_administration": ["dosage_and_administration"],
    "contraindications": ["contraindications", "do_not_use"],
    "warnings_and_cautions": ["boxed_warning", "warnings_and_cautions", "warnings", "precautions",
                              "ask_doctor", "stop_use", "when_using", "pregnancy_or_breast_feeding"],
    "adverse_reactions": ["adverse_reactions"],
    "drug_interactions": ["drug_interactions"],
    "information_for_patients": ["information_for_patients"],
}

# Common names a doctor or patient may write, US and Tunisia/France. Checked by hand.
HAND_ALIASES = {
    "acetaminophen": ["paracetamol", "Tylenol", "Panadol", "Doliprane", "Dafalgan", "Efferalgan"],
    "ibuprofen": ["Advil", "Motrin", "Brufen", "Nurofen"],
    "naproxen": ["Aleve", "Naprosyn"],
    "diclofenac sodium": ["diclofenac", "Voltaren", "Cataflam"],
    "aspirin": ["acetylsalicylic acid", "Bayer Aspirin", "Aspegic", "Kardegic"],
    "amoxicillin": ["Amoxil", "Clamoxyl"],
    "amoxicillin and clavulanate potassium": ["Augmentin", "amoxicillin clavulanate", "co-amoxiclav", "amoxicillin/clavulanate"],
    "azithromycin": ["Zithromax"],
    "ciprofloxacin": ["Cipro", "Ciprobay"],
    "doxycycline hyclate": ["Vibramycin"],
    "cephalexin": ["Keflex", "cefalexin"],
    "metronidazole": ["Flagyl"],
    "nitrofurantoin": ["Macrobid", "Macrodantin"],
    "metformin hydrochloride": ["Glucophage"],
    "glimepiride": ["Amaryl"],
    "sitagliptin": ["Januvia"],
    "insulin glargine": ["Lantus", "Basaglar", "Toujeo"],
    "atorvastatin calcium": ["Lipitor", "Tahor"],
    "rosuvastatin calcium": ["Crestor"],
    "simvastatin": ["Zocor"],
    "amlodipine besylate": ["Norvasc", "Amlor"],
    "lisinopril": ["Zestril", "Prinivil"],
    "ramipril": ["Altace", "Triatec"],
    "losartan potassium": ["Cozaar"],
    "valsartan": ["Diovan", "Tareg"],
    "hydrochlorothiazide": ["HCTZ", "Microzide", "Esidrex"],
    "furosemide": ["Lasix", "Lasilix"],
    "spironolactone": ["Aldactone"],
    "bisoprolol fumarate": ["Concor", "Zebeta"],
    "metoprolol tartrate": ["Lopressor"],
    "carvedilol": ["Coreg", "Kredex"],
    "warfarin sodium": ["Coumadin"],
    "apixaban": ["Eliquis"],
    "clopidogrel": ["Plavix"],
    "omeprazole": ["Prilosec", "Mopral"],
    "pantoprazole sodium": ["Protonix", "Inipomp"],
    "esomeprazole magnesium": ["Nexium", "Inexium"],
    "famotidine": ["Pepcid"],
    "ondansetron": ["Zofran"],
    "metoclopramide": ["Reglan", "Primperan"],
    "levothyroxine sodium": ["Synthroid", "Levothyrox", "Levoxyl"],
    "prednisone": ["Deltasone", "Cortancyl"],
    "prednisolone": ["Solupred", "Orapred"],
    "tramadol hydrochloride": ["Ultram", "Topalgic"],
    "gabapentin": ["Neurontin"],
    "pregabalin": ["Lyrica"],
    "sertraline hydrochloride": ["Zoloft"],
    "fluoxetine hydrochloride": ["Prozac"],
    "escitalopram oxalate": ["Lexapro", "Seroplex"],
    "amitriptyline hydrochloride": ["Elavil", "Laroxyl"],
    "alprazolam": ["Xanax"],
    "montelukast sodium": ["Singulair"],
    "albuterol sulfate": ["salbutamol", "Ventolin", "ProAir"],
    "fluticasone propionate": ["Flonase", "Flixonase", "Flixotide"],
    "cetirizine hydrochloride": ["Zyrtec", "Virlix"],
    "loratadine": ["Claritin", "Clarityne"],
    "allopurinol": ["Zyloprim", "Zyloric"],
    "colchicine": ["Colcrys"],
    "tamsulosin hydrochloride": ["Flomax", "Omix"],
}

HEADING = re.compile(
    r"^\s*(\d+(\.\d+)*\.?\s+)?(INDICATIONS (AND|&) USAGE|INDICATIONS|USES?|PURPOSES?|DOSAGE (AND|&) ADMINISTRATION|DIRECTIONS"
    r"|CONTRAINDICATIONS|DO NOT USE|BOXED WARNING|WARNINGS? (AND|&) PRECAUTIONS|WARNINGS|PRECAUTIONS|GENERAL PRECAUTIONS"
    r"|ADVERSE REACTIONS|DRUG INTERACTIONS|PATIENT COUNSELING INFORMATION|INFORMATION FOR PATIENTS"
    r"|ASK A DOCTOR OR PHARMACIST BEFORE USE IF YOU ARE|ASK A DOCTOR BEFORE USE IF( YOU HAVE)?"
    r"|STOP USE AND ASK A DOCTOR IF|WHEN USING THIS PRODUCT)\b\s*[:.]?", re.I)


def clean(text):
    """Drop the numbered heading ("1 INDICATIONS AND USAGE"), cross-refs "( 7.1 )", extra spaces."""
    text = re.sub(r"\s+", " ", text).strip()
    text = HEADING.sub("", text, count=1).strip()
    text = re.sub(r"\(\s*\d+(\.\d+)*(\s*,\s*\d+(\.\d+)*)*\s*\)", "", text)
    text = re.sub(r"\[\s*see [^\]]*\]", "", text)
    return re.sub(r"\s{2,}", " ", text).strip()


def interactions_from_precautions(label):
    text = " ".join(label.get("precautions", []))
    m = re.search(r"Drug Interactions?:?\s(.*?)(?=\s(Drug/Laboratory|Carcinogenesis|Pregnancy|Nursing Mothers|Pediatric Use)\b|$)",
                  text, flags=re.S)
    return m.group(1) if m else ""


def build(key, raw):
    label = raw["label"]
    o = label.get("openfda", {})
    sections = {}
    for sec, fields in MAPPING.items():
        if sec == "warnings_and_cautions" and "warnings_and_cautions" in label:
            fields = ["boxed_warning", "warnings_and_cautions"]           # newer label: do not repeat old fields
        parts = [clean(" ".join(label[f])) for f in fields if label.get(f)]
        sections[sec] = " ".join(p for p in parts if p)
    if not sections["drug_interactions"]:
        sections["drug_interactions"] = clean(" ".join(label.get("ask_doctor_or_pharmacist", []))) \
            or clean(interactions_from_precautions(label))
    set_id = label.get("set_id", "")
    return {
        "drug_generic": key,
        "brand_names": o.get("brand_name", []),
        "product_type": (o.get("product_type") or [""])[0],
        "route": o.get("route", []),
        "set_id": set_id,
        "effective_time": label.get("effective_time", ""),
        "url": f"https://dailymed.nlm.nih.gov/dailymed/lookup.cfm?setid={set_id}",
        "openfda_query": raw["query"],
        "sections": sections,
    }


def brand_aliases(keys, raws):
    """alias -> drug key. openFDA brands (minus generic-looking names), short generics, hand list.
    An alias that points to two different drugs is dropped."""
    found = {}

    def add(alias, key):
        a = alias.strip()
        if a and a.lower() not in keys:
            found.setdefault(a.lower(), (a, set()))[1].add(key)

    for key in keys:
        words = key.split()
        for term, _count in raws[key]["brands"]:
            low = term.lower()
            if words[0] in low or any(w in low for w in ("pain", "fever", "relief", "childrens", "infants", "headache")):
                continue                                   # generic or store-brand name: useless or ambiguous
            add(term.title() if term.isupper() else term, key)
        if len(words) > 1 and "and" not in words:
            add(words[0], key)                             # "metformin" -> "metformin hydrochloride"
        for a in HAND_ALIASES.get(key, []):
            add(a, key)
    rows = sorted((a, next(iter(k))) for a, k in found.values() if len(k) == 1)
    dropped = sorted(a for a, k in found.values() if len(k) > 1)
    return rows, dropped


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "data" / "drug_list.csv", encoding="utf-8") as f:
        drug_rows = list(csv.DictReader(f))
    keys = [r["drug_generic"].strip() for r in drug_rows]
    raws = {k: json.loads((RAW / f"{k.replace(' ', '_')}.json").read_text(encoding="utf-8")) for k in keys}

    empty = []
    for key in keys:
        doc = build(key, raws[key])
        (OUT / f"{key.replace(' ', '_')}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
        empty += [f"{key}:{s}" for s, t in doc["sections"].items() if not t]

    aliases, dropped = brand_aliases(set(keys), raws)
    with open(ROOT / "data" / "brand_to_generic.csv", "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["alias", "drug_generic"])
        w.writerows(aliases)

    by_key = {}
    for a, k in aliases:
        if a.lower() != k.split()[0]:
            by_key.setdefault(k, []).append(a)
    with open(ROOT / "data" / "drug_list.csv", "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["drug_generic", "brand_names", "notes"])
        for r in drug_rows:
            k = r["drug_generic"].strip()
            w.writerow([k, "|".join(by_key.get(k, [])),
                        f"{raws[k]['label']['openfda'].get('product_type', [''])[0].lower()}, {'/'.join(raws[k]['label']['openfda'].get('route', [])).lower()}"])

    print(f"{len(keys)} drugs processed, {len(aliases)} aliases ({len(dropped)} ambiguous dropped: {dropped})")
    print(f"empty sections ({len(empty)}): {empty}")


if __name__ == "__main__":
    main()
