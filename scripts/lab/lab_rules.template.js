// SW_Lab — lab value rules (Person 4). Pure code, no LLM: name normalisation, unit conversion,
// range comparison and critical check. Tables below are GENERATED from data/*.csv by
// scripts/lab/build_lab_code.py — edit the CSVs, not this block.
/*__TABLES__*/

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
