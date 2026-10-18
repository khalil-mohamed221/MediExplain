#!/usr/bin/env python3
"""
Generate synthetic test documents for MediExplain (Person 2 - Vision).

All patients, doctors and clinics are invented. No real medical document is
used anywhere in this project.

Output: documents/RX-001.png, RX-002.png, LAB-001.png, LAB-001.pdf
"""
import pathlib
from playwright.sync_api import sync_playwright

OUT = pathlib.Path(__file__).resolve().parent.parent / "test_set" / "documents"
OUT.mkdir(parents=True, exist_ok=True)

CSS = """
<style>
  @page { size: A4; margin: 0; }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 48px 56px;
    width: 1240px; min-height: 1754px;
    background: #fff; color: #111;
    font-family: "DejaVu Sans", Arial, sans-serif; font-size: 17px; line-height: 1.5;
  }
  .clinic { display: flex; justify-content: space-between;
            border-bottom: 3px solid #1a3a5c; padding-bottom: 14px; }
  .clinic h1 { margin: 0; font-size: 27px; color: #1a3a5c; letter-spacing: .3px; }
  .clinic .sub { font-size: 15px; color: #444; margin-top: 4px; }
  .clinic .right { text-align: right; font-size: 14px; color: #444; }
  .patient { display: flex; gap: 56px; margin: 26px 0 18px; font-size: 16px; }
  .patient div span { color: #555; display: inline-block; min-width: 78px; }
  .rxmark { font-size: 46px; font-weight: 700; color: #1a3a5c;
            font-family: "DejaVu Serif", Georgia, serif; margin: 10px 0 4px; }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; }
  .rx td { padding: 13px 10px; border-bottom: 1px solid #ccc; vertical-align: top; }
  .rx .n { width: 34px; color: #666; }
  .rx .drug { font-weight: 700; font-size: 18px; }
  .rx .sig { color: #222; font-size: 16px; }
  .rx .note { color: #555; font-size: 14px; font-style: italic; }
  .lab th { background: #eef2f6; border: 1px solid #a8b6c4; padding: 9px 8px;
            font-size: 15px; text-align: left; }
  .lab td { border: 1px solid #c3ccd5; padding: 9px 8px; font-size: 16px; }
  .lab .num { text-align: right; font-family: "DejaVu Sans Mono", monospace; }
  .lab .flag { text-align: center; font-weight: 700; width: 46px; }
  .flagH { color: #b00; } .flagL { color: #0050b0; }
  .sect { margin-top: 26px; font-weight: 700; font-size: 15px;
          color: #1a3a5c; text-transform: uppercase; letter-spacing: .6px; }
  .sign { margin-top: 54px; display: flex; justify-content: flex-end; }
  .sign .box { text-align: center; width: 290px; border-top: 1px solid #444; padding-top: 7px;
               font-size: 14px; color: #444; }
  .foot { position: absolute; bottom: 34px; left: 56px; right: 56px;
          font-size: 11px; color: #999; border-top: 1px solid #e3e3e3; padding-top: 8px;
          display: flex; justify-content: space-between; }
</style>
"""

FOOT = ('<div class="foot"><span>SYNTHETIC DOCUMENT — generated for software testing. '
        'Not a real prescription or report.</span><span>{ref}</span></div>')


def page(body, ref):
    return f"<!doctype html><html><head><meta charset='utf-8'>{CSS}</head><body>{body}{FOOT.format(ref=ref)}</body></html>"


RX001 = page("""
<div class="clinic">
  <div>
    <h1>Northside Family Clinic</h1>
    <div class="sub">14 Rue des Oliviers, Tunis &middot; Tel 71 555 018</div>
  </div>
  <div class="right">
    Dr. Sofiane Haddad, MD<br>Internal Medicine<br>Reg. No. 44-21887
  </div>
</div>

<div class="patient">
  <div><span>Patient:</span> Karim Belhaj</div>
  <div><span>Age:</span> 54 y</div>
  <div><span>Sex:</span> M</div>
  <div><span>Date:</span> 11/10/2026</div>
</div>

<div class="rxmark">&#8478;</div>

<table class="rx">
  <tr>
    <td class="n">1.</td>
    <td><div class="drug">Amoxicillin 500 mg</div>
        <div class="sig">1 capsule PO TID x 7 days</div>
        <div class="note">finish the full course</div></td>
  </tr>
  <tr>
    <td class="n">2.</td>
    <td><div class="drug">Ibuprofen 400 mg</div>
        <div class="sig">1 tab BID PRN pain, after food</div></td>
  </tr>
  <tr>
    <td class="n">3.</td>
    <td><div class="drug">Lisinopril 10 mg</div>
        <div class="sig">1 tab QD in the morning</div>
        <div class="note">continue long term</div></td>
  </tr>
</table>

<div class="sect">Follow-up</div>
<div>Review in 10 days. Blood pressure check at next visit.</div>

<div class="sign"><div class="box">Signature &amp; stamp</div></div>
""", "RX-001")


RX002 = page("""
<div class="clinic">
  <div>
    <h1>Cabinet M&eacute;dical Les Berges</h1>
    <div class="sub">Immeuble Yasmine, Lac 2, Tunis &middot; Tel 71 555 902</div>
  </div>
  <div class="right">
    Dr. Amira Trabelsi, MD<br>General Practice<br>Reg. No. 44-30155
  </div>
</div>

<div class="patient">
  <div><span>Patient:</span> Nadia Cherif</div>
  <div><span>Age:</span> 61 y</div>
  <div><span>Sex:</span> F</div>
  <div><span>Date:</span> 14/10/2026</div>
</div>

<div class="rxmark">&#8478;</div>

<table class="rx">
  <tr>
    <td class="n">1.</td>
    <td><div class="drug">Augmentin 625 mg</div>
        <div class="sig">1 tab BID x 5 days</div></td>
  </tr>
  <tr>
    <td class="n">2.</td>
    <td><div class="drug">Gliclazide 80 mg</div>
        <div class="sig">1 tab QD before breakfast</div></td>
  </tr>
  <tr>
    <td class="n">3.</td>
    <td><div class="drug">Metformin 850 mg</div>
        <div class="sig">1 tab BID with meals</div></td>
  </tr>
  <tr>
    <td class="n">4.</td>
    <td><div class="drug">Atorvastatin 20 mg</div>
        <div class="sig">1 tab QHS</div></td>
  </tr>
</table>

<div class="sect">Follow-up</div>
<div>HbA1c and lipid panel in 3 months.</div>

<div class="sign"><div class="box">Signature &amp; stamp</div></div>
""", "RX-002")


LAB001 = page("""
<div class="clinic">
  <div>
    <h1>Laboratoire Ibn Sina</h1>
    <div class="sub">Analyses M&eacute;dicales &middot; 9 Avenue Habib Bourguiba, Tunis</div>
  </div>
  <div class="right">
    Report No. LB-2026-04417<br>Collected 15/10/2026 08:10<br>Reported 15/10/2026 16:40
  </div>
</div>

<div class="patient">
  <div><span>Patient:</span> Karim Belhaj</div>
  <div><span>Age:</span> 54 y</div>
  <div><span>Sex:</span> M</div>
  <div><span>Referred by:</span> Dr. S. Haddad</div>
</div>

<div class="sect">Biochemistry</div>
<table class="lab">
  <tr><th>Test</th><th>Result</th><th>Unit</th><th>Reference range</th><th>Flag</th></tr>
  <tr><td>Sodium</td><td class="num">138</td><td>mmol/L</td><td>135 &ndash; 145</td><td class="flag"></td></tr>
  <tr><td>Potassium</td><td class="num">6.8</td><td>mmol/L</td><td>3.5 &ndash; 5.1</td><td class="flag flagH">H</td></tr>
  <tr><td>Chloride</td><td class="num">102</td><td>mmol/L</td><td>98 &ndash; 107</td><td class="flag"></td></tr>
  <tr><td>Creatinine</td><td class="num">1.4</td><td>mg/dL</td><td>0.7 &ndash; 1.3</td><td class="flag flagH">H</td></tr>
  <tr><td>Glucose, fasting</td><td class="num">126</td><td>mg/dL</td><td>70 &ndash; 99</td><td class="flag flagH">H</td></tr>
  <tr><td>Hemoglobin A1c</td><td class="num">7.2</td><td>%</td><td>4.0 &ndash; 5.6</td><td class="flag flagH">H</td></tr>
  <tr><td>ALT (SGPT)</td><td class="num">58</td><td>U/L</td><td>7 &ndash; 56</td><td class="flag flagH">H</td></tr>
  <tr><td>Total cholesterol</td><td class="num">214</td><td>mg/dL</td><td>&lt; 200</td><td class="flag flagH">H</td></tr>
</table>

<div class="sect">Haematology</div>
<table class="lab">
  <tr><th>Test</th><th>Result</th><th>Unit</th><th>Reference range</th><th>Flag</th></tr>
  <tr><td>Hemoglobin</td><td class="num">13.2</td><td>g/dL</td><td>13.0 &ndash; 17.0</td><td class="flag"></td></tr>
  <tr><td>White blood cells</td><td class="num">8.4</td><td>k/mm&sup3;</td><td>4.0 &ndash; 11.0</td><td class="flag"></td></tr>
  <tr><td>Platelets</td><td class="num">243</td><td>k/mm&sup3;</td><td>150 &ndash; 400</td><td class="flag"></td></tr>
</table>

<div class="sign"><div class="box">Biologist signature</div></div>
""", "LAB-001")


DOCS = [("RX-001", RX001), ("RX-002", RX002), ("LAB-001", LAB001)]

with sync_playwright() as p:
    browser = p.chromium.launch()
    pg = browser.new_page(viewport={"width": 1240, "height": 1754}, device_scale_factor=1)
    for name, html in DOCS:
        pg.set_content(html, wait_until="networkidle")
        pg.screenshot(path=str(OUT / f"{name}.png"), full_page=True)
        print("wrote", OUT / f"{name}.png")
    # one PDF as well, so Analyze Document can be tested
    pg.set_content(LAB001, wait_until="networkidle")
    pg.pdf(path=str(OUT / "LAB-001.pdf"), format="A4", print_background=True)
    print("wrote", OUT / "LAB-001.pdf")
    browser.close()
