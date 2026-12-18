// Checks that the demo page uses the same core as src/, and that the seed data is consistent.
const test = require('node:test'), assert = require('node:assert/strict');
const fs = require('fs'), path = require('path');
const { loadCore, csvValues, src } = require('./load.js');
const html = fs.readFileSync(path.join(__dirname, '..', 'docs', 'index.html'), 'utf8');
const C = loadCore();

test('page contains Core.gs word for word', () => assert.ok(html.includes(src('Core.gs'))));
test('page seed matches a fresh build from build/seed.js', () => {
  const { build } = require('../build/build.js'); const S = build();
  assert.ok(html.includes('var SEED = ' + JSON.stringify(S) + ';'));
});
test('seed: invoice numbers are in order with no gaps or repeats, and match the CSV', () => {
  const { build } = require('../build/build.js'); const S = build(); const nums = S.invoices.map(i => i.number);
  assert.deepEqual(JSON.parse(JSON.stringify(C.findNumberProblems(nums))), []);
  const seqs = nums.map(n => C.parseInvoiceNumber(n).seq); assert.deepEqual(seqs, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  const issue = S.invoices.map(i => i.issueDate); assert.deepEqual(issue.slice().sort(), issue);
  assert.deepEqual(csvValues('invoice_register.csv').slice(1).map(r => r[0]), nums);
  S.invoices.forEach(i => assert.equal(i.totals.net + i.totals.vat, i.totals.gross));
});
test('seed: has what the demo needs to show', () => {
  const { build } = require('../build/build.js'); const S = build();
  assert.ok(S.invoices.some(i => i.docType === 'Export invoice') && S.invoices.some(i => i.docType === 'VAT invoice'));
  assert.ok(S.bills.some(b => b.check) && S.bills.some(b => b.paid)); assert.ok(S.parties.some(p => p.type === 'Customer' && !p.country));
  const items = S.invoices.map(i => { const owed = C.outstandingPence(i, S.payments); return { id: i.number, kind: 'in', due: i.dueDate, amountPence: owed > 0 ? owed : i.totals.gross, paid: owed <= 0 }; }).concat(S.bills.map(b => ({ id: b.id, kind: 'out', due: b.due, amountPence: b.amountPence, paid: b.paid })));
  assert.ok(S.payments.length >= 2 && S.payments.some(p => p.amountPence < S.invoices.find(i => i.number === p.invoice).totals.gross), 'seed has a part payment');
  const r = C.buildCashflow({ today: S.demoToday, opening: S.opening / 100, items });
  assert.equal(r.overdue.length, 4); assert.equal(r.later.length, 2); assert.equal(r.lowest.date, '2026-12-15'); assert.equal(r.lowest.closingPence, 28750);
});
test('page text rules: no banned words, no em dashes, no demo wording in the app, disclosure outside it', () => {
  const body = html.replace(/<script>[\s\S]*?<\/script>/g, '').replace(/<footer[\s\S]*?<\/footer>/, '');
  assert.ok(/InterNova demo build \(invented data, no real customer\)/.test(html), 'title disclosure');
  assert.ok(/InterNova demo build with invented data and no real customer/.test(html), 'Demo tools disclosure');
  ['Simulated', 'simulated', 'Demo build', 'Not tax advice', 'Not a real', 'example rate', 'made-up'].forEach(w => assert.ok(!body.includes(w) && !html.replace(/<script>[\s\S]*?<\/script>/g, '').replace(/<footer[\s\S]*?<\/footer>/, '').includes(w), w));
  const js = html.slice(html.indexOf('(function () {')); ['Simulated', 'simulated'].forEach(w => assert.ok(!js.includes(w), 'js ' + w));
  assert.ok(!/\u2014/.test(html), 'em dash found');
  ['delve', 'unlock', 'elevate', 'leverage', 'seamless', 'robust', 'streamline'].forEach(w => assert.ok(!new RegExp('\\b' + w, 'i').test(body), w));
  const emails = html.match(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g) || []; emails.forEach(e => assert.ok(/example\.com$/.test(e), e));
  assert.ok(!/https?:\/\/(?!fonts\.(googleapis|gstatic)\.com)/.test(html.replace(/https?:\/\/www\.w3\.org[^"']*/g, '')), 'unexpected external URL');
});
test('logo comes from the one shared file, header and footer', () => {
  assert.equal((html.match(/src="assets\/internova-logo\.png"/g) || []).length, 2);
  assert.ok(fs.existsSync(path.join(__dirname, '..', 'docs', 'assets', 'internova-logo.png')));
  assert.ok(fs.existsSync(path.join(__dirname, '..', 'docs', 'assets', 'products', 'BX-KRAFT-M-NAT.jpg')), 'photos sit beside docs/index.html');
});
test('only palette colours are used', () => {
  const ok = new Set(['#111D36', '#007B80', '#31D6CF', '#F5D698', '#FDF7EA', '#4C68B7', '#F2F5FA', '#E0F9F8', '#B7F1EE', '#262626', '#FFFFFF', '#FFF', '#9B2335', '#FBEEF0', '#F5E9EB', '#DBDDE1']);
  const found = (html.replace(/<script>\s*var SEED[\s\S]*?<\/script>/, '').match(/#[0-9A-Fa-f]{6}\b|#[0-9A-Fa-f]{3}\b/g) || []).map(x => x.toUpperCase()).filter(x => !/^#[0-9]+$/.test(x));
  const bad = [...new Set(found.filter(x => !ok.has(x)))]; assert.deepEqual(bad, []);
});
