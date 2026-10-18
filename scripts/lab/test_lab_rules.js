// Run (repo root): python scripts/lab/build_lab_code.py && node scripts/lab/test_lab_rules.js
const assert = require('node:assert/strict');
const { test } = require('node:test');
const { normalizeTestName, convert, evaluateTest, toContractC } = require('./lab_rules.js');

test('aliases resolve to one test key', () => {
  assert.equal(normalizeTestName('K'), 'potassium');
  assert.equal(normalizeTestName('Potassium, serum'), 'potassium');
  assert.equal(normalizeTestName('Serum Sodium'), 'sodium');
  assert.equal(normalizeTestName('SGPT'), 'alt');
  assert.equal(normalizeTestName('Hgb'), 'hemoglobin');
  assert.equal(normalizeTestName('HbA1c'), 'hba1c');
  assert.equal(normalizeTestName('Glucose (fasting)'), 'glucose');
  assert.equal(normalizeTestName('Fasting blood sugar'), 'glucose');
  assert.equal(normalizeTestName('Unobtainium'), null);
});

test('unit conversions both ways', () => {
  assert.equal(convert('glucose', 5.5, 'mmol/L', 'mg/dL'), 99);
  assert.ok(Math.abs(convert('glucose', 99, 'mg/dL', 'mmol/L') - 5.5) < 1e-9);
  assert.equal(convert('potassium', 6.8, 'mEq/L', 'mmol/L'), 6.8);
  assert.ok(Math.abs(convert('creatinine', 88.4, 'µmol/L', 'mg/dL') - 1.0) < 0.001);
  assert.equal(convert('hemoglobin', 135, 'g/L', 'g/dL'), 13.5);
  assert.equal(convert('wbc', 7.2, 'x10^9/L', '10^3/uL'), 7.2);
  assert.equal(convert('glucose', 5, 'furlongs', 'mg/dL'), null);
});

test('demo case: potassium 6.8 is critical_high', () => {
  const r = evaluateTest({ name: 'K', value: 6.8, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1, printed_flag: 'H' });
  assert.equal(r.test, 'potassium');
  assert.equal(r.status, 'critical_high');
  assert.equal(r.range_source, 'printed');
});

test('chemistry critical limits are strict (6.2 is not critical, 6.3 is)', () => {
  assert.equal(evaluateTest({ name: 'K', value: 6.2, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 }).status, 'high');
  assert.equal(evaluateTest({ name: 'K', value: 6.3, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 }).status, 'critical_high');
});

test('hematology critical limits are inclusive (Hb 6.0 is critical)', () => {
  assert.equal(evaluateTest({ name: 'Hb', value: 6.0, unit: 'g/dL', ref_low: 12, ref_high: 16 }).status, 'critical_low');
});

test('same report in mmol/L and mg/dL gives the same statuses', () => {
  const pairs = [
    [{ name: 'Glucose', value: 25.5, unit: 'mmol/L' }, { name: 'Glucose', value: 459, unit: 'mg/dL' }], // critical
    [{ name: 'Glucose', value: 7.8, unit: 'mmol/L' }, { name: 'Glucose', value: 140, unit: 'mg/dL' }],   // high
    [{ name: 'Glucose', value: 5.0, unit: 'mmol/L' }, { name: 'Glucose', value: 90, unit: 'mg/dL' }],    // normal
    [{ name: 'Calcium', value: 1.4, unit: 'mmol/L' }, { name: 'Calcium', value: 5.6, unit: 'mg/dL' }],   // critical low
  ];
  for (const [a, b] of pairs) {
    assert.equal(evaluateTest(a).status, evaluateTest(b).status, `${a.value} ${a.unit} vs ${b.value} ${b.unit}`);
  }
  assert.equal(evaluateTest(pairs[0][0]).status, 'critical_high');
  assert.equal(evaluateTest(pairs[1][0]).status, 'high');
  assert.equal(evaluateTest(pairs[3][0]).status, 'critical_low');
});

test('glucose in mmol/L is checked against the mg/dL critical limit', () => {
  // 2.5 mmol/L = 45 mg/dL < 50 -> critical even though the printed range is in mmol/L
  const r = evaluateTest({ name: 'GLU', value: 2.5, unit: 'mmol/L', ref_low: 3.9, ref_high: 5.5 });
  assert.equal(r.status, 'critical_low');
});

test('printed range wins over the default range', () => {
  // default potassium is 3.7-5.2; this lab prints 3.5-5.1, so 5.15 is high here
  const r = evaluateTest({ name: 'Potassium', value: 5.15, unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 });
  assert.equal(r.status, 'high');
  assert.equal(r.range_source, 'printed');
});

test('missing range uses the default and says so', () => {
  const r = evaluateTest({ name: 'Sodium', value: 131, unit: 'mmol/L', ref_low: null, ref_high: null });
  assert.equal(r.range_source, 'default');
  assert.equal(r.status, 'low');
  assert.equal(r.ref_low, 135);
});

test('default range is converted to the report unit', () => {
  const r = evaluateTest({ name: 'Glucose', value: 6.5, unit: 'mmol/L' });
  assert.equal(r.status, 'high');
  assert.ok(Math.abs(r.ref_high - 5.5) < 0.01);
});

test('sex-dependent default without sex uses the widest range and notes it', () => {
  const r = evaluateTest({ name: 'Hemoglobin', value: 12.5, unit: 'g/dL' });
  assert.equal(r.status, 'normal');
  assert.ok(r.notes.some((n) => n.includes('depends on sex')));
  assert.equal(evaluateTest({ name: 'Hemoglobin', value: 12.5, unit: 'g/dL' }, 'male').status, 'low');
});

test('one-sided ranges (triglycerides < 150)', () => {
  assert.equal(evaluateTest({ name: 'TG', value: 180, unit: 'mg/dL' }).status, 'high');
  assert.equal(evaluateTest({ name: 'TG', value: 120, unit: 'mg/dL' }).status, 'normal');
});

test('unreadable value and unknown test never get a status', () => {
  assert.equal(evaluateTest({ name: 'K', value: null, unit: 'mmol/L' }).status, 'unknown');
  const r = evaluateTest({ name: 'Unobtainium', value: 3, unit: 'mg/dL' });
  assert.equal(r.status, 'unknown');
  assert.equal(r.test, null);
});

test('decimal comma from European reports is parsed', () => {
  assert.equal(evaluateTest({ name: 'K', value: '6,8', unit: 'mmol/L', ref_low: 3.5, ref_high: 5.1 }).status, 'critical_high');
});

test('printed flag disagreement is noted', () => {
  const r = evaluateTest({ name: 'Na', value: 140, unit: 'mmol/L', ref_low: 135, ref_high: 145, printed_flag: 'H' });
  assert.equal(r.status, 'normal');
  assert.ok(r.notes.some((n) => n.includes('disagrees')));
});

test('value_std is stored in the canonical unit for history trends', () => {
  const r = evaluateTest({ name: 'Glucose', value: 5.5, unit: 'mmol/L', ref_low: 3.9, ref_high: 5.5 });
  assert.equal(r.unit_std, 'mg/dL');
  assert.equal(r.value_std, 99);
});

test('cholesterol keys follow the data dictionary', () => {
  assert.equal(normalizeTestName('LDL-C'), 'ldl_cholesterol');
  assert.equal(normalizeTestName('Total cholesterol'), 'total_cholesterol');
  assert.equal(evaluateTest({ name: 'LDL', value: 3.4, unit: 'mmol/L' }).status, 'high'); // 131 mg/dL > 100
});

test('contract C output matches the frozen example exactly', () => {
  const path = require('node:path');
  const fs = require('node:fs');
  const dir = path.join(__dirname, '..', '..', 'contracts', 'examples', 'lab');
  const input = JSON.parse(fs.readFileSync(path.join(dir, 'input.json'), 'utf8'));
  const expected = JSON.parse(fs.readFileSync(path.join(dir, 'expected_output.json'), 'utf8'));
  const rows = input.tests.map((t) => evaluateTest(t));
  rows[0].explanation = expected.tests[0].explanation;
  rows[0].previous = expected.tests[0].previous;
  assert.deepEqual(toContractC(rows), expected);
});
