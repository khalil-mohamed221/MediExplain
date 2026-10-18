// SW_Lab — lab value rules (Person 4). Pure code, no LLM: name normalisation, unit conversion,
// range comparison and critical check. Tables below are GENERATED from data/*.csv by
// scripts/lab/build_lab_code.py — edit the CSVs, not this block.
const LAB_TESTS = [{"test": "hemoglobin", "aliases": "Hb|Hgb|HGB|Haemoglobin|Hemoglobin", "canonical_unit": "g/dL", "other_units": "g/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/hemoglobin-test/"}, {"test": "hematocrit", "aliases": "Hct|HCT|PCV|Packed cell volume|Haematocrit|Hematocrit", "canonical_unit": "%", "other_units": "L/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/hematocrit-test/"}, {"test": "wbc", "aliases": "WBC|WBC count|White blood cells|White blood count|White cell count|Leukocytes|Leukocyte count|TLC", "canonical_unit": "10^3/uL", "other_units": "10^9/L|cells/uL", "medlineplus_url": "https://medlineplus.gov/lab-tests/white-blood-count-wbc/"}, {"test": "rbc", "aliases": "RBC|RBC count|Red blood cells|Red cell count|Erythrocytes|Erythrocyte count", "canonical_unit": "10^6/uL", "other_units": "10^12/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/red-blood-cell-rbc-count/"}, {"test": "platelets", "aliases": "PLT|Platelets|Platelet count|Thrombocytes|Thrombocyte count", "canonical_unit": "10^3/uL", "other_units": "10^9/L|cells/uL", "medlineplus_url": "https://medlineplus.gov/lab-tests/platelet-tests/"}, {"test": "mcv", "aliases": "Mean cell volume (MCV)|MCV|Mean corpuscular volume|Mean cell volume", "canonical_unit": "fL", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/red-blood-cell-rbc-indices/"}, {"test": "mch", "aliases": "Mean cell hemoglobin (MCH)|MCH|Mean corpuscular hemoglobin", "canonical_unit": "pg", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/red-blood-cell-rbc-indices/"}, {"test": "mchc", "aliases": "Mean cell hemoglobin concentration (MCHC)|MCHC|Mean corpuscular hemoglobin concentration", "canonical_unit": "g/dL", "other_units": "g/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/red-blood-cell-rbc-indices/"}, {"test": "glucose", "aliases": "Glucose|GLU|Blood glucose|Blood sugar|FBG|FBS|FPG|Fasting glucose|Fasting blood sugar|Fasting plasma glucose|Glucose fasting", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/blood-glucose-test/"}, {"test": "hba1c", "aliases": "Hemoglobin A1c|HbA1c|A1C|Hb A1c|Glycated hemoglobin|Glycosylated hemoglobin|Glycohemoglobin", "canonical_unit": "%", "other_units": "mmol/mol", "medlineplus_url": "https://medlineplus.gov/lab-tests/hemoglobin-a1c-hba1c-test/"}, {"test": "creatinine", "aliases": "Creatinine|Creat|CREA|Cr|Serum creatinine", "canonical_unit": "mg/dL", "other_units": "umol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/creatinine-test/"}, {"test": "bun", "aliases": "Blood urea nitrogen (BUN)|BUN|Urea nitrogen|Blood urea nitrogen", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/bun-blood-urea-nitrogen/"}, {"test": "egfr", "aliases": "eGFR|GFR|Estimated GFR", "canonical_unit": "mL/min/1.73m2", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/estimated-glomerular-filtration-rate-egfr-and-gfr-tests/"}, {"test": "uric_acid", "aliases": "Uric acid|UA|Urate|Serum urate", "canonical_unit": "mg/dL", "other_units": "umol/L|mg/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/uric-acid-test/"}, {"test": "uacr", "aliases": "Urine albumin/creatinine ratio|UACR|ACR|Albumin/creatinine ratio|Microalbumin", "canonical_unit": "mg/g", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/microalbumin-creatinine-ratio/"}, {"test": "potassium", "aliases": "K|K+|Potassium|Serum potassium", "canonical_unit": "mmol/L", "other_units": "mEq/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/potassium-blood-test/"}, {"test": "sodium", "aliases": "Na|Na+|Sodium|Serum sodium", "canonical_unit": "mmol/L", "other_units": "mEq/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/sodium-blood-test/"}, {"test": "chloride", "aliases": "Cl|Cl-|Chloride|Serum chloride", "canonical_unit": "mmol/L", "other_units": "mEq/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/chloride-blood-test/"}, {"test": "bicarbonate", "aliases": "Bicarbonate (CO2)|CO2|HCO3|Bicarbonate|Total CO2|TCO2", "canonical_unit": "mmol/L", "other_units": "mEq/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/electrolyte-panel/"}, {"test": "calcium", "aliases": "Calcium (total)|Ca|Calcium|Total calcium|Serum calcium", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/calcium-blood-test/"}, {"test": "magnesium", "aliases": "Mg|Mag|Magnesium", "canonical_unit": "mg/dL", "other_units": "mmol/L|mEq/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/magnesium-blood-test/"}, {"test": "phosphate", "aliases": "Phosphate|Phosphorus|Phos|PO4|P|Inorganic phosphorus", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/phosphate-in-blood/"}, {"test": "alt", "aliases": "ALT|SGPT|GPT|ALAT|Alanine aminotransferase|Alanine transaminase", "canonical_unit": "U/L", "other_units": "IU/L|ukat/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/alt-blood-test/"}, {"test": "ast", "aliases": "AST|SGOT|GOT|ASAT|Aspartate aminotransferase|Aspartate transaminase", "canonical_unit": "U/L", "other_units": "IU/L|ukat/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/ast-test/"}, {"test": "alp", "aliases": "ALP|Alk phos|ALK PHOS|Alkaline phosphatase", "canonical_unit": "U/L", "other_units": "IU/L|ukat/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/alkaline-phosphatase/"}, {"test": "bilirubin_total", "aliases": "Bilirubin (total)|Total bilirubin|T. Bil|T.Bil|TBIL|Bilirubin|Bilirubin total", "canonical_unit": "mg/dL", "other_units": "umol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/bilirubin-blood-test/"}, {"test": "bilirubin_direct", "aliases": "Bilirubin (direct)|Direct bilirubin|D. Bil|D.Bil|DBIL|Conjugated bilirubin|Bilirubin direct", "canonical_unit": "mg/dL", "other_units": "umol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/bilirubin-blood-test/"}, {"test": "albumin", "aliases": "ALB|Albumin|Serum albumin", "canonical_unit": "g/dL", "other_units": "g/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/albumin-blood-test/"}, {"test": "ggt", "aliases": "GGT|Gamma GT|Gamma-GT|GGTP|Gamma-glutamyl transferase", "canonical_unit": "U/L", "other_units": "IU/L|ukat/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/gamma-glutamyl-transferase-ggt-test/"}, {"test": "total_cholesterol", "aliases": "Total cholesterol|Cholesterol|CHOL|TC|Cholesterol total", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/cholesterol-levels/"}, {"test": "hdl_cholesterol", "aliases": "HDL|HDL-C|HDL cholesterol", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/cholesterol-levels/"}, {"test": "ldl_cholesterol", "aliases": "LDL|LDL-C|LDL cholesterol", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/cholesterol-levels/"}, {"test": "triglycerides", "aliases": "Triglycerides|TG|Trig|TRIG", "canonical_unit": "mg/dL", "other_units": "mmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/triglycerides-test/"}, {"test": "tsh", "aliases": "TSH|Thyrotropin|Thyroid stimulating hormone", "canonical_unit": "mIU/L", "other_units": "uIU/mL|uU/mL", "medlineplus_url": "https://medlineplus.gov/lab-tests/tsh-thyroid-stimulating-hormone-test/"}, {"test": "free_t4", "aliases": "FT4|Free T4|Free thyroxine", "canonical_unit": "ng/dL", "other_units": "pmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/thyroxine-t4-test/"}, {"test": "free_t3", "aliases": "FT3|Free T3|Free triiodothyronine", "canonical_unit": "pg/mL", "other_units": "pmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/triiodothyronine-t3-tests/"}, {"test": "ferritin", "aliases": "Ferritin|Serum ferritin", "canonical_unit": "ng/mL", "other_units": "ug/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/ferritin-blood-test/"}, {"test": "iron", "aliases": "Iron|Serum iron|Fe|Serum Fe", "canonical_unit": "ug/dL", "other_units": "umol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/iron-tests/"}, {"test": "vitamin_d", "aliases": "Vitamin D (25-OH)|Vitamin D|Vit D|25-OH vitamin D|25(OH)D|25-hydroxyvitamin D", "canonical_unit": "ng/mL", "other_units": "nmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/vitamin-d-test/"}, {"test": "vitamin_b12", "aliases": "Vitamin B12|B12|Vit B12|Cobalamin", "canonical_unit": "pg/mL", "other_units": "pmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/vitamin-b-test/"}, {"test": "folate", "aliases": "Folate|Folic acid", "canonical_unit": "ng/mL", "other_units": "nmol/L", "medlineplus_url": "https://medlineplus.gov/lab-tests/vitamin-b-test/"}, {"test": "crp", "aliases": "CRP|C-reactive protein|C reactive protein", "canonical_unit": "mg/L", "other_units": "mg/dL", "medlineplus_url": "https://medlineplus.gov/lab-tests/c-reactive-protein-crp-test/"}, {"test": "esr", "aliases": "ESR|Sed rate|Sedimentation rate|Erythrocyte sedimentation rate", "canonical_unit": "mm/h", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/erythrocyte-sedimentation-rate-esr/"}, {"test": "pt", "aliases": "PT|Prothrombin time|Pro time", "canonical_unit": "s", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/prothrombin-time-test-and-inr-ptinr/"}, {"test": "inr", "aliases": "INR|PT/INR|International normalized ratio", "canonical_unit": "ratio", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/prothrombin-time-test-and-inr-ptinr/"}, {"test": "psa", "aliases": "PSA|Total PSA|Prostate-specific antigen", "canonical_unit": "ng/mL", "other_units": "", "medlineplus_url": "https://medlineplus.gov/lab-tests/prostate-specific-antigen-psa-test/"}];
const UNIT_CONVERSIONS = [{"test": "potassium", "from_unit": "mEq/L", "to_unit": "mmol/L", "multiply_by": 1.0, "add": 0.0, "note": "same number for monovalent ions"}, {"test": "sodium", "from_unit": "mEq/L", "to_unit": "mmol/L", "multiply_by": 1.0, "add": 0.0, "note": "same number for monovalent ions"}, {"test": "chloride", "from_unit": "mEq/L", "to_unit": "mmol/L", "multiply_by": 1.0, "add": 0.0, "note": "same number for monovalent ions"}, {"test": "bicarbonate", "from_unit": "mEq/L", "to_unit": "mmol/L", "multiply_by": 1.0, "add": 0.0, "note": "same number for monovalent ions"}, {"test": "glucose", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 18.0, "add": 0.0, "note": ""}, {"test": "total_cholesterol", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 38.67, "add": 0.0, "note": ""}, {"test": "hdl_cholesterol", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 38.67, "add": 0.0, "note": ""}, {"test": "ldl_cholesterol", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 38.67, "add": 0.0, "note": ""}, {"test": "triglycerides", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 88.57, "add": 0.0, "note": ""}, {"test": "creatinine", "from_unit": "umol/L", "to_unit": "mg/dL", "multiply_by": 0.011312, "add": 0.0, "note": "divide by 88.4"}, {"test": "calcium", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 4.008, "add": 0.0, "note": ""}, {"test": "magnesium", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 2.431, "add": 0.0, "note": ""}, {"test": "magnesium", "from_unit": "mEq/L", "to_unit": "mg/dL", "multiply_by": 1.2155, "add": 0.0, "note": ""}, {"test": "phosphate", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 3.097, "add": 0.0, "note": ""}, {"test": "bilirubin_total", "from_unit": "umol/L", "to_unit": "mg/dL", "multiply_by": 0.05848, "add": 0.0, "note": "divide by 17.1"}, {"test": "bilirubin_direct", "from_unit": "umol/L", "to_unit": "mg/dL", "multiply_by": 0.05848, "add": 0.0, "note": "divide by 17.1"}, {"test": "albumin", "from_unit": "g/L", "to_unit": "g/dL", "multiply_by": 0.1, "add": 0.0, "note": ""}, {"test": "hemoglobin", "from_unit": "g/L", "to_unit": "g/dL", "multiply_by": 0.1, "add": 0.0, "note": ""}, {"test": "mchc", "from_unit": "g/L", "to_unit": "g/dL", "multiply_by": 0.1, "add": 0.0, "note": ""}, {"test": "hematocrit", "from_unit": "L/L", "to_unit": "%", "multiply_by": 100.0, "add": 0.0, "note": ""}, {"test": "uric_acid", "from_unit": "umol/L", "to_unit": "mg/dL", "multiply_by": 0.016812, "add": 0.0, "note": "divide by 59.48"}, {"test": "uric_acid", "from_unit": "mg/L", "to_unit": "mg/dL", "multiply_by": 0.1, "add": 0.0, "note": ""}, {"test": "bun", "from_unit": "mmol/L", "to_unit": "mg/dL", "multiply_by": 2.801, "add": 0.0, "note": "urea nitrogen in mmol/L"}, {"test": "iron", "from_unit": "umol/L", "to_unit": "ug/dL", "multiply_by": 5.585, "add": 0.0, "note": ""}, {"test": "ferritin", "from_unit": "ug/L", "to_unit": "ng/mL", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "vitamin_d", "from_unit": "nmol/L", "to_unit": "ng/mL", "multiply_by": 0.4006, "add": 0.0, "note": "divide by 2.496"}, {"test": "vitamin_b12", "from_unit": "pmol/L", "to_unit": "pg/mL", "multiply_by": 1.355, "add": 0.0, "note": ""}, {"test": "folate", "from_unit": "nmol/L", "to_unit": "ng/mL", "multiply_by": 0.4413, "add": 0.0, "note": "divide by 2.266"}, {"test": "free_t4", "from_unit": "pmol/L", "to_unit": "ng/dL", "multiply_by": 0.0777, "add": 0.0, "note": "divide by 12.87"}, {"test": "free_t3", "from_unit": "pmol/L", "to_unit": "pg/mL", "multiply_by": 0.651, "add": 0.0, "note": "divide by 1.536"}, {"test": "crp", "from_unit": "mg/dL", "to_unit": "mg/L", "multiply_by": 10.0, "add": 0.0, "note": ""}, {"test": "tsh", "from_unit": "uIU/mL", "to_unit": "mIU/L", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "tsh", "from_unit": "uU/mL", "to_unit": "mIU/L", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "wbc", "from_unit": "10^9/L", "to_unit": "10^3/uL", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "wbc", "from_unit": "cells/uL", "to_unit": "10^3/uL", "multiply_by": 0.001, "add": 0.0, "note": ""}, {"test": "platelets", "from_unit": "10^9/L", "to_unit": "10^3/uL", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "platelets", "from_unit": "cells/uL", "to_unit": "10^3/uL", "multiply_by": 0.001, "add": 0.0, "note": ""}, {"test": "rbc", "from_unit": "10^12/L", "to_unit": "10^6/uL", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "hba1c", "from_unit": "mmol/mol", "to_unit": "%", "multiply_by": 0.09148, "add": 2.152, "note": "IFCC to NGSP"}, {"test": "alt", "from_unit": "IU/L", "to_unit": "U/L", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "ast", "from_unit": "IU/L", "to_unit": "U/L", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "alp", "from_unit": "IU/L", "to_unit": "U/L", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "ggt", "from_unit": "IU/L", "to_unit": "U/L", "multiply_by": 1.0, "add": 0.0, "note": ""}, {"test": "alt", "from_unit": "ukat/L", "to_unit": "U/L", "multiply_by": 60.0, "add": 0.0, "note": ""}, {"test": "ast", "from_unit": "ukat/L", "to_unit": "U/L", "multiply_by": 60.0, "add": 0.0, "note": ""}, {"test": "alp", "from_unit": "ukat/L", "to_unit": "U/L", "multiply_by": 60.0, "add": 0.0, "note": ""}, {"test": "ggt", "from_unit": "ukat/L", "to_unit": "U/L", "multiply_by": 60.0, "add": 0.0, "note": ""}];
const DEFAULT_RANGES = [{"test": "hemoglobin", "unit": "g/dL", "sex": "male", "low": 13.8, "high": 17.2, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-02-27) https://medlineplus.gov/ency/article/003645.htm - adults"}, {"test": "hemoglobin", "unit": "g/dL", "sex": "female", "low": 12.1, "high": 15.1, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-02-27) https://medlineplus.gov/ency/article/003645.htm - adults"}, {"test": "hematocrit", "unit": "%", "sex": "male", "low": 37.0, "high": 48.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-02-27) https://medlineplus.gov/ency/article/003646.htm"}, {"test": "hematocrit", "unit": "%", "sex": "female", "low": 34.0, "high": 43.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-02-27) https://medlineplus.gov/ency/article/003646.htm"}, {"test": "wbc", "unit": "10^3/uL", "sex": "any", "low": 4.5, "high": 11.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-03) https://medlineplus.gov/ency/article/003643.htm"}, {"test": "rbc", "unit": "10^6/uL", "sex": "male", "low": 4.2, "high": 5.7, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-02-27) https://medlineplus.gov/ency/article/003644.htm"}, {"test": "rbc", "unit": "10^6/uL", "sex": "female", "low": 3.8, "high": 5.1, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-02-27) https://medlineplus.gov/ency/article/003644.htm"}, {"test": "platelets", "unit": "10^3/uL", "sex": "any", "low": 150.0, "high": 400.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-03) https://medlineplus.gov/ency/article/003647.htm"}, {"test": "mcv", "unit": "fL", "sex": "any", "low": 80.0, "high": 100.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2024-10-14) https://medlineplus.gov/ency/article/003642.htm"}, {"test": "mch", "unit": "pg", "sex": "any", "low": 27.0, "high": 32.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2024-10-14) https://medlineplus.gov/ency/article/003642.htm"}, {"test": "mchc", "unit": "g/dL", "sex": "any", "low": 32.0, "high": 36.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2024-10-14) https://medlineplus.gov/ency/article/003642.htm"}, {"test": "glucose", "unit": "mg/dL", "sex": "any", "low": 70.0, "high": 99.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-01-10) https://medlineplus.gov/ency/article/003482.htm - fasting"}, {"test": "hba1c", "unit": "%", "sex": "any", "low": 0.0, "high": 5.7, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-05-18) https://medlineplus.gov/ency/article/003640.htm - normal is below 5.7 (high bound exclusive)"}, {"test": "creatinine", "unit": "mg/dL", "sex": "male", "low": 0.7, "high": 1.3, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-07-13) https://medlineplus.gov/ency/article/003475.htm"}, {"test": "creatinine", "unit": "mg/dL", "sex": "female", "low": 0.5, "high": 0.95, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-07-13) https://medlineplus.gov/ency/article/003475.htm"}, {"test": "bun", "unit": "mg/dL", "sex": "any", "low": 6.0, "high": 20.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-05-19) https://medlineplus.gov/ency/article/003474.htm"}, {"test": "uric_acid", "unit": "mg/dL", "sex": "male", "low": 4.0, "high": 8.6, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-04-01) https://medlineplus.gov/ency/article/003476.htm"}, {"test": "uric_acid", "unit": "mg/dL", "sex": "female", "low": 3.0, "high": 7.1, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-04-01) https://medlineplus.gov/ency/article/003476.htm"}, {"test": "potassium", "unit": "mmol/L", "sex": "any", "low": 3.7, "high": 5.2, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-05-19) https://medlineplus.gov/ency/article/003484.htm"}, {"test": "sodium", "unit": "mmol/L", "sex": "any", "low": 135.0, "high": 145.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-11-06) https://medlineplus.gov/ency/article/003481.htm"}, {"test": "chloride", "unit": "mmol/L", "sex": "any", "low": 98.0, "high": 107.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-05-19) https://medlineplus.gov/ency/article/003485.htm"}, {"test": "bicarbonate", "unit": "mmol/L", "sex": "any", "low": 23.0, "high": 29.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-05-19) https://medlineplus.gov/ency/article/003469.htm"}, {"test": "calcium", "unit": "mg/dL", "sex": "any", "low": 8.8, "high": 10.3, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-11-06) https://medlineplus.gov/ency/article/003477.htm"}, {"test": "magnesium", "unit": "mg/dL", "sex": "any", "low": 1.7, "high": 2.2, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-13) https://medlineplus.gov/ency/article/003487.htm"}, {"test": "phosphate", "unit": "mg/dL", "sex": "any", "low": 2.8, "high": 4.5, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-11-06) https://medlineplus.gov/ency/article/003478.htm - adults"}, {"test": "alt", "unit": "U/L", "sex": "any", "low": 4.0, "high": 36.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-01-01) https://medlineplus.gov/ency/article/003473.htm"}, {"test": "ast", "unit": "U/L", "sex": "any", "low": 8.0, "high": 33.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-01-01) https://medlineplus.gov/ency/article/003472.htm"}, {"test": "alp", "unit": "U/L", "sex": "any", "low": 40.0, "high": 129.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-05-19) https://medlineplus.gov/ency/article/003470.htm"}, {"test": "bilirubin_total", "unit": "mg/dL", "sex": "any", "low": 0.1, "high": 1.2, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-13) https://medlineplus.gov/ency/article/003479.htm"}, {"test": "bilirubin_direct", "unit": "mg/dL", "sex": "any", "low": 0.0, "high": 0.3, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-13) https://medlineplus.gov/ency/article/003479.htm - less than 0.3"}, {"test": "albumin", "unit": "g/dL", "sex": "any", "low": 3.4, "high": 5.4, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-13) https://medlineplus.gov/ency/article/003480.htm"}, {"test": "ggt", "unit": "U/L", "sex": "any", "low": 5.0, "high": 40.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-01-01) https://medlineplus.gov/ency/article/003458.htm"}, {"test": "total_cholesterol", "unit": "mg/dL", "sex": "any", "low": 0.0, "high": 200.0, "source": "MedlinePlus Lab Tests (checked 2026-10-17) https://medlineplus.gov/lab-tests/cholesterol-levels/ - adults 20+; healthy is below 200"}, {"test": "ldl_cholesterol", "unit": "mg/dL", "sex": "any", "low": 0.0, "high": 100.0, "source": "MedlinePlus Lab Tests (checked 2026-10-17) https://medlineplus.gov/lab-tests/cholesterol-levels/ - adults 20+; healthy is below 100"}, {"test": "triglycerides", "unit": "mg/dL", "sex": "any", "low": 0.0, "high": 150.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2024-07-14) https://medlineplus.gov/ency/article/003493.htm - normal is below 150"}, {"test": "tsh", "unit": "mIU/L", "sex": "any", "low": 0.4, "high": 4.8, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-01-25) https://medlineplus.gov/ency/article/003684.htm"}, {"test": "free_t4", "unit": "ng/dL", "sex": "any", "low": 0.8, "high": 1.9, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-01-25) https://medlineplus.gov/ency/article/003517.htm"}, {"test": "ferritin", "unit": "ng/mL", "sex": "male", "low": 30.0, "high": 400.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-01-10) https://medlineplus.gov/ency/article/003490.htm"}, {"test": "ferritin", "unit": "ng/mL", "sex": "female", "low": 13.0, "high": 150.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-01-10) https://medlineplus.gov/ency/article/003490.htm"}, {"test": "iron", "unit": "ug/dL", "sex": "male", "low": 59.0, "high": 158.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-01-10) https://medlineplus.gov/ency/article/003488.htm"}, {"test": "iron", "unit": "ug/dL", "sex": "female", "low": 37.0, "high": 145.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-01-10) https://medlineplus.gov/ency/article/003488.htm"}, {"test": "vitamin_d", "unit": "ng/mL", "sex": "any", "low": 30.0, "high": 80.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-05-18) https://medlineplus.gov/ency/article/003569.htm - level many experts recommend"}, {"test": "vitamin_b12", "unit": "pg/mL", "sex": "any", "low": 299.0, "high": 1054.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2026-01-10) https://medlineplus.gov/ency/article/003705.htm"}, {"test": "crp", "unit": "mg/L", "sex": "any", "low": 0.0, "high": 3.0, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-01-28) https://medlineplus.gov/ency/article/003356.htm - most healthy adults below 0.3 mg/dL"}, {"test": "pt", "unit": "s", "sex": "any", "low": 11.0, "high": 13.5, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-03) https://medlineplus.gov/ency/article/003652.htm - not on blood thinners"}, {"test": "inr", "unit": "ratio", "sex": "any", "low": 0.8, "high": 1.1, "source": "MedlinePlus Medical Encyclopedia (reviewed 2025-02-03) https://medlineplus.gov/ency/article/003652.htm - not on blood thinners; warfarin target is often 2.0-3.0"}];
const CRITICAL_VALUES = [{"test": "potassium", "unit": "mmol/L", "critical_low": 2.8, "critical_high": 6.2, "source": "University of Iowa Health Care critical values, adults >16 years (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "sodium", "unit": "mmol/L", "critical_low": 120.0, "critical_high": 160.0, "source": "University of Iowa Health Care critical values, all (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "glucose", "unit": "mg/dL", "critical_low": 50.0, "critical_high": 450.0, "source": "University of Iowa Health Care critical values, >1 month through adults (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "calcium", "unit": "mg/dL", "critical_low": 6.0, "critical_high": 13.0, "source": "University of Iowa Health Care critical values, all (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "magnesium", "unit": "mg/dL", "critical_low": 1.0, "critical_high": 4.7, "source": "University of Iowa Health Care critical values, all (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "bicarbonate", "unit": "mmol/L", "critical_low": 10.0, "critical_high": 50.0, "source": "University of Iowa Health Care critical values, all (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "hemoglobin", "unit": "g/dL", "critical_low": 6.0, "critical_high": 22.0, "source": "University of Iowa Health Care critical values, adults (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "hematocrit", "unit": "%", "critical_low": 18.0, "critical_high": 55.0, "source": "University of Iowa Health Care critical values, adults (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "platelets", "unit": "10^3/uL", "critical_low": 10.0, "critical_high": 1000.0, "source": "University of Iowa Health Care critical values, all (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "wbc", "unit": "10^3/uL", "critical_low": 1.0, "critical_high": 50.0, "source": "University of Iowa Health Care critical values, all (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}, {"test": "inr", "unit": "ratio", "critical_low": null, "critical_high": 4.0, "source": "University of Iowa Health Care critical values, venous (checked 2026-10-17) https://www.healthcare.uiowa.edu/path_handbook/Appendix/Common/UN_CRIT_LAB_VAL.html"}];

// The source list uses "less than / greater than" for chemistry but "less than or equal /
// greater than or equal" for hematology (UIHC critical values page), so the limit itself is
// critical only for these tests.
const INCLUSIVE_CRITICAL = new Set(['hemoglobin', 'hematocrit', 'platelets', 'wbc', 'inr']);

const normKey = (s) => String(s ?? '').toLowerCase().replace(/[^a-z0-9+]/g, '');

const ALIAS = {};
for (const t of LAB_TESTS) {
  for (const a of [t.test, ...t.aliases.split('|')]) {
    if (a) ALIAS[normKey(a)] = t.test;
  }
}
const TEST_INFO = Object.fromEntries(LAB_TESTS.map((t) => [t.test, t]));

function normalizeTestName(name) {
  const raw = String(name ?? '');
  const tries = [
    raw,
    raw.replace(/\(.*?\)/g, ''),                              // "Potassium (K)" -> "Potassium"
    raw.replace(/^(serum|s\.|plasma|blood)\s+/i, ''),         // "Serum sodium" -> "sodium"
    raw.replace(/[,\-]\s*(serum|plasma|blood|total)\s*$/i, ''), // "Potassium, serum" -> "Potassium"
    (raw.match(/\(([^)]+)\)/) || [])[1],                      // "Potassium (K)" -> "K"
  ];
  for (const t of tries) {
    const key = ALIAS[normKey(t)];
    if (key) return key;
  }
  return null;
}

function normalizeUnit(u) {
  let s = String(u ?? '').trim().toLowerCase();
  s = s.replace(/[µμ]/g, 'u').replace(/³/g, '^3').replace(/\s+/g, '');
  s = s.replace(/^mcg/, 'ug').replace(/mcl$/, 'ul').replace(/mcmol/, 'umol').replace(/mckat/, 'ukat');
  s = s.replace(/^x/, '').replace(/10\*|10e/, '10^');
  const map = {
    'k/ul': '10^3/ul', 'k/mm^3': '10^3/ul', 'k/mm3': '10^3/ul', '10^3/mm^3': '10^3/ul', '10^3/mm3': '10^3/ul',
    'thou/ul': '10^3/ul', '1000/ul': '10^3/ul', 'g/l(10^9)': '10^9/l', 'giga/l': '10^9/l',
    'm/ul': '10^6/ul', 'mill/ul': '10^6/ul', 'million/ul': '10^6/ul', '10^6/mm^3': '10^6/ul', '10^6/mm3': '10^6/ul',
    'tera/l': '10^12/l', 'sec': 's', 'secs': 's', 'seconds': 's', 'mm/hr': 'mm/h', 'mm/1sthour': 'mm/h',
    'gm/dl': 'g/dl', 'miu/ml': 'miu/l', 'uiu/ml': 'uiu/ml', 'cells/mm^3': 'cells/ul', 'cells/mm3': 'cells/ul',
    'iu/l': 'iu/l', 'u/l': 'u/l', '': '',
  };
  return map[s] ?? s;
}

// Convert a value of `test` from `unit` to `toUnit`. Returns null when no rule exists.
function convert(test, value, unit, toUnit) {
  const from = normalizeUnit(unit);
  const to = normalizeUnit(toUnit);
  if (from === to) return value;
  for (const c of UNIT_CONVERSIONS) {
    if (c.test !== test) continue;
    const cf = normalizeUnit(c.from_unit);
    const ct = normalizeUnit(c.to_unit);
    if (cf === from && ct === to) return value * c.multiply_by + c.add;
    if (cf === to && ct === from) return (value - c.add) / c.multiply_by; // reverse direction
  }
  return null;
}

// Default range for a test; sex unknown -> widest adult range across sexes.
function defaultRange(test, sex) {
  const rows = DEFAULT_RANGES.filter((r) => r.test === test);
  if (!rows.length) return null;
  const exact = rows.find((r) => r.sex === sex) || rows.find((r) => r.sex === 'any');
  if (exact) return { ...exact, widened: false };
  const lows = rows.map((r) => r.low).filter((v) => v !== null);
  const highs = rows.map((r) => r.high).filter((v) => v !== null);
  return {
    ...rows[0],
    low: lows.length ? Math.min(...lows) : null,
    high: highs.length ? Math.max(...highs) : null,
    widened: rows.length > 1,
  };
}

const round = (v) => (v === null || v === undefined ? null : Math.round(v * 1000) / 1000);

// One contract-A test row -> one contract-C row (without explanation / previous).
function evaluateTest(row, sex = null) {
  const out = {
    name_on_doc: row.name ?? null,
    test: normalizeTestName(row.name),
    value: row.value ?? null,
    unit: row.unit ?? null,
    ref_low: row.ref_low ?? null,
    ref_high: row.ref_high ?? null,
    range_source: null,
    status: 'unknown',
    value_std: null,
    unit_std: null,
    guide_url: null,
    notes: [],
  };
  const value = typeof out.value === 'string' ? parseFloat(out.value.replace(',', '.')) : out.value;
  if (value === null || Number.isNaN(value)) {
    out.notes.push('value missing or unreadable');
    return out;
  }
  out.value = value;
  if (!out.test) {
    out.notes.push('test name not in our list');
  } else {
    const info = TEST_INFO[out.test];
    out.guide_url = info.medlineplus_url;
    out.unit_std = info.canonical_unit;
    out.value_std = round(convert(out.test, value, out.unit, info.canonical_unit));
    if (out.value_std === null) out.notes.push(`cannot convert ${out.unit} to ${info.canonical_unit}`);
  }

  // 1. Critical check (code decides urgency, never the LLM).
  const crit = out.test && CRITICAL_VALUES.find((c) => c.test === out.test);
  const inclusive = INCLUSIVE_CRITICAL.has(out.test);
  if (crit) {
    const v = convert(out.test, value, out.unit, crit.unit);
    if (v === null) {
      out.notes.push('critical check not possible (unit)');
    } else {
      const below = crit.critical_low !== null && (inclusive ? v <= crit.critical_low : v < crit.critical_low);
      const above = crit.critical_high !== null && (inclusive ? v >= crit.critical_high : v > crit.critical_high);
      if (below) out.status = 'critical_low';
      if (above) out.status = 'critical_high';
    }
  }

  // 2. Range: the printed range wins; the default range is used only when nothing is printed.
  let low = out.ref_low, high = out.ref_high, cmp = value;
  if (low !== null || high !== null) {
    out.range_source = 'printed';
  } else if (out.test) {
    const d = defaultRange(out.test, sex);
    const v = d && convert(out.test, value, out.unit, d.unit);
    if (d && v !== null) {
      out.range_source = 'default';
      low = d.low; high = d.high; cmp = v;
      out.ref_low = round(convert(out.test, d.low, d.unit, out.unit) ?? d.low);
      out.ref_high = round(convert(out.test, d.high, d.unit, out.unit) ?? d.high);
      if (d.low === null) out.ref_low = null;
      if (d.high === null) out.ref_high = null;
      if (d.widened) out.notes.push('default range depends on sex; widest adult range used');
    }
  }
  if (out.status.startsWith('critical')) return out;
  if (low === null && high === null) {
    out.notes.push('no printed or default range');
    return out;
  }
  if (low !== null && cmp < low) out.status = 'low';
  else if (high !== null && cmp > high) out.status = 'high';
  else out.status = 'normal';

  const flag = String(row.printed_flag ?? '').toUpperCase();
  if ((flag.startsWith('H') && out.status !== 'high') || (flag.startsWith('L') && out.status !== 'low')) {
    out.notes.push(`printed flag ${flag} disagrees with computed status`);
  }
  return out;
}

// Contract C is frozen: value_std / unit_std / guide_url / notes stay inside SW_Lab
// (SW_History stores value_std so trends work across units). Strip them before returning.
function toContractC(rows) {
  const tests = rows.map((r) => ({
    name_on_doc: r.name_on_doc, test: r.test, value: r.value, unit: r.unit,
    ref_low: r.ref_low, ref_high: r.ref_high, range_source: r.range_source, status: r.status,
    explanation: r.explanation ?? '', previous: r.previous ?? null,
  }));
  return { tests, has_critical: tests.some((t) => t.status.startsWith('critical')) };
}

if (typeof module !== 'undefined') {
  module.exports = { normalizeTestName, normalizeUnit, convert, defaultRange, evaluateTest, toContractC };
}

// ---- n8n entry point: one input item per contract-A test row ----
// Output keeps the internal fields (value_std, unit_std, guide_url, notes) for the Lab agent and
// SW_History; the last Code node of SW_Lab calls toContractC() to return frozen contract C.
// Optional: pass `sex` ("male" | "female") on each item if the Reader ever extracts it.
return $input.all().map((item) => ({ json: evaluateTest(item.json, item.json.sex ?? null) }));
