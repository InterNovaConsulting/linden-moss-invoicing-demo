const test = require('node:test'), assert = require('node:assert/strict');
const { loadCore } = require('./load.js');
const C = loadCore();
const same = (a, b) => assert.deepStrictEqual(JSON.parse(JSON.stringify(a)), b);

const products = [
  { sku: 'AA-1', name: 'Box', pricePence: 62, vatRate: 20 },
  { sku: 'BB-2', name: 'Ribbon', pricePence: 285, vatRate: 20 },
  { sku: 'CC-3', name: 'Twine', pricePence: 120, vatRate: 5 },
  { sku: 'DD-4', name: 'Guide', pricePence: 350, vatRate: 0 },
  { sku: 'ZZ-0', name: 'Free sample', pricePence: 0, vatRate: 20 }
];
const clients = [
  { id: 'C1', name: 'Local Co', email: 'h@example.com', terms: '30 days', country: 'United Kingdom' },
  { id: 'C2', name: 'Euro Co', email: 'e@example.com', terms: '14 days', country: 'Germany' },
  { id: 'C3', name: 'Far Co', email: 'f@example.com', terms: 'Due on receipt', country: 'United States' },
  { id: 'C4', name: 'Blank Co', email: 'b@example.com', terms: '30 days', country: '' },
  { id: 'C5', name: 'Odd Terms Co', email: 'o@example.com', terms: 'when you can', country: 'United Kingdom' }
];
const ctx = { products, clients, today: '2026-12-14' };
const good = () => ({ clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '10', price: '' }] });
const texts = errs => errs.map(e => e.text).join(' || ');

test('toPence: clean amounts', () => {
  assert.equal(C.toPence('12.50'), 1250); assert.equal(C.toPence('£1,234.5'), 123450); assert.equal(C.toPence(0.1 + 0.2), 30);
  assert.equal(C.toPence(1.005), 101); assert.equal(C.toPence(-2.5), -250); assert.equal(C.toPence('-0.05'), -5); assert.equal(C.toPence(0), 0);
});
test('toPence: bad input gives null', () => {
  ['', 'abc', '1.234', '1..2', null, undefined, NaN, Infinity, {}, '12 pounds', '--3'].forEach(v => assert.equal(C.toPence(v), null, String(v)));
});
test('formatMoney', () => {
  assert.equal(C.formatMoney(123456), '£1,234.56'); assert.equal(C.formatMoney(5), '£0.05'); assert.equal(C.formatMoney(-250), '-£2.50'); assert.equal(C.formatMoney(0), '£0.00');
  assert.equal(C.formatMoney(100000000), '£1,000,000.00');
});
test('VAT maths: standard, reduced and zero', () => {
  assert.equal(C.vatPence(10000, 20), 2000); assert.equal(C.vatPence(10000, 5), 500); assert.equal(C.vatPence(10000, 0), 0);
  assert.equal(C.vatPence(0, 20), 0);
});
test('VAT rounding is half up to the penny', () => {
  assert.equal(C.vatPence(2, 20), 0);   // 0.4p
  assert.equal(C.vatPence(3, 20), 1);   // 0.6p
  assert.equal(C.vatPence(5, 10), 1);   // 0.5p rounds up
  assert.equal(C.vatPence(62, 20), 12); // 12.4p
  assert.equal(C.vatPence(1234, 12.5), 154); // 154.25
  assert.equal(C.vatPence(-5, 10), -1); // symmetric for credit notes
  assert.equal(C.vatPence(99999999, 20), 20000000); // 19,999,999.8 -> 20,000,000
});
test('VAT rejects bad rates', () => {
  [-1, 101, NaN, '20', null, undefined].forEach(r => assert.equal(C.vatPence(100, r), null, String(r)));
});
test('line maths: per-line VAT then added up', () => {
  const a = C.lineAmounts(10, 62, 20, true);
  same(a, { net: 620, vat: 124, gross: 744 });
  same(C.lineAmounts(10, 62, 20, false), { net: 620, vat: 0, gross: 620 });
  // 3 lines of 2p net at 20%: each line VAT rounds to 0 so total VAT is 0 (documented policy: round each line)
  assert.equal(C.lineAmounts(1, 2, 20, true).vat, 0);
});

test('quantity parsing', () => {
  assert.equal(C.parseQty('12').value, 12); assert.equal(C.parseQty(' 7 ').value, 7); assert.equal(C.parseQty('3.0').value, 3);
  assert.equal(C.parseQty('').reason, 'missing'); assert.equal(C.parseQty(null).reason, 'missing'); assert.equal(C.parseQty('   ').reason, 'missing');
  assert.equal(C.parseQty('2.5').reason, 'notwhole'); assert.equal(C.parseQty('0').reason, 'toosmall'); assert.equal(C.parseQty('-4').reason, 'toosmall');
  assert.equal(C.parseQty('ten').reason, 'notnumber'); assert.equal(C.parseQty('1e3').reason, 'notnumber'); assert.equal(C.parseQty('100000').reason, 'toobig');
  assert.equal(C.parseQty('99999').ok, true);
});

test('document type follows country', () => {
  assert.equal(C.docTypeFor('United Kingdom'), 'VAT invoice'); assert.equal(C.docTypeFor('Germany'), 'Export invoice'); assert.equal(C.docTypeFor('United States'), 'Export invoice');
  assert.equal(C.vatTreatmentFor('United Kingdom'), 'Local'); assert.equal(C.vatTreatmentFor('Ireland'), 'EU'); assert.equal(C.vatTreatmentFor('Australia'), 'Outside EU');
  C.countryList().forEach(n => assert.ok(['Local', 'EU', 'Outside EU'].includes(C.vatTreatmentFor(n)), n));
  assert.equal(C.countryList().length, 9);
  ['', null, undefined, 'Local', 'EU', 'united kingdom', 'Atlantis', 'toString'].forEach(v => assert.equal(C.docTypeFor(v), null, String(v)));
});
test('payment terms', () => {
  assert.equal(C.parseTerms('30 days'), 30); assert.equal(C.parseTerms('1 day'), 1); assert.equal(C.parseTerms('Due on receipt'), 0); assert.equal(C.parseTerms(' 14 Days '), 14);
  ['', 'soon', '-5 days', null, '30'].forEach(v => assert.equal(C.parseTerms(v), null, String(v)));
});

// ---- dates ----
test('dates: strict parsing', () => {
  assert.equal(C.parseISODate('2028-02-29'), '2028-02-29'); assert.equal(C.parseISODate('2027-02-29'), null);
  ['2026-13-01', '2026-00-10', '2026-04-31', '14/12/2026', '2026-1-1', '', null, 20261214].forEach(v => assert.equal(C.parseISODate(v), null, String(v)));
});
test('dates: UK order and Date objects', () => {
  assert.equal(C.normaliseDate('14/12/2026'), '2026-12-14'); assert.equal(C.normaliseDate('1/2/2026'), '2026-02-01'); assert.equal(C.normaliseDate('31/04/2026'), null);
  assert.equal(C.normaliseDate(new Date(2026, 11, 14, 23, 59)), '2026-12-14'); assert.equal(C.normaliseDate(new Date('nope')), null);
  assert.equal(C.normaliseDate(' 2026-12-14 '), '2026-12-14');
});
test('dates: adding days across month, year, leap day and clock changes', () => {
  assert.equal(C.addDays('2026-12-31', 1), '2027-01-01'); assert.equal(C.addDays('2028-02-28', 1), '2028-02-29'); assert.equal(C.addDays('2027-02-28', 1), '2027-03-01');
  assert.equal(C.addDays('2026-03-28', 1), '2026-03-29'); assert.equal(C.addDays('2026-03-28', 2), '2026-03-30'); // UK clocks go forward on 29 March 2026
  assert.equal(C.addDays('2026-10-24', 2), '2026-10-26'); // and back on 25 October
  assert.equal(C.addDays('2026-12-14', -14), '2026-11-30'); assert.equal(C.addDays('2026-12-14', 0), '2026-12-14');
  assert.equal(C.daysBetween('2026-03-28', '2026-03-30'), 2); assert.equal(C.daysBetween('2026-10-24', '2026-10-26'), 2); assert.equal(C.daysBetween('2026-12-14', '2026-12-10'), -4);
  assert.equal(C.daysBetween('2027-12-14', '2028-12-14'), 366);
});
test('dates: display and due dates', () => {
  assert.equal(C.formatUK('2026-12-04'), '4 Dec 2026'); assert.equal(C.formatUK('2026-12-14', true), 'Mon 14 Dec 2026');
  assert.equal(C.dueDate('2026-12-14', '30 days'), '2027-01-13'); assert.equal(C.dueDate('2026-12-14', 'Due on receipt'), '2026-12-14');
  assert.equal(C.dueDate('2026-12-14', 'whenever'), null); assert.equal(C.dueDate('bad', '30 days'), null);
});

// ---- numbering ----
test('invoice numbers: format and parse', () => {
  assert.equal(C.formatInvoiceNumber(2026, 1), 'INV-2026-0001'); assert.equal(C.formatInvoiceNumber(2026, 9999), 'INV-2026-9999'); assert.equal(C.formatInvoiceNumber(2026, 10000), 'INV-2026-10000');
  same(C.parseInvoiceNumber('INV-2026-0045'), { year: 2026, seq: 45 }); same(C.parseInvoiceNumber('INV-2026-10000'), { year: 2026, seq: 10000 });
  ['INV-26-0001', 'inv-2026-0001', 'INV-2026-1', '', null, 'INV-2026-00x1'].forEach(v => assert.equal(C.parseInvoiceNumber(v), null, String(v)));
});
test('invoice numbers: first of the year starts at 0001', () => {
  assert.equal(C.nextInvoiceNumber(2027, 0, ['INV-2026-0010']).number, 'INV-2027-0001');
  assert.equal(C.nextInvoiceNumber(2026, 0, []).number, 'INV-2026-0001');
});
test('invoice numbers: in order, no repeats, even if the counter is lost or the log is short', () => {
  const log = ['INV-2026-0001', 'INV-2026-0002', 'INV-2026-0003'];
  assert.equal(C.nextInvoiceNumber(2026, 3, log).number, 'INV-2026-0004');
  assert.equal(C.nextInvoiceNumber(2026, 0, log).number, 'INV-2026-0004');   // counter lost
  assert.equal(C.nextInvoiceNumber(2026, 7, log).number, 'INV-2026-0008');   // log row deleted: counter wins
  assert.equal(C.nextInvoiceNumber(2026, '3', log).number, 'INV-2026-0004'); // counter saved as text
  assert.equal(C.nextInvoiceNumber(2026, NaN, log).number, 'INV-2026-0004');
  assert.equal(C.nextInvoiceNumber(2026, 3, ['junk', null, 'INV-2025-0099']).number, 'INV-2026-0004');
});
test('invoice numbers: 1000 in a row have no gaps and no repeats', () => {
  const log = []; let counter = 0;
  for (let i = 0; i < 1000; i++) { const n = C.nextInvoiceNumber(2026, counter, log); log.push(n.number); counter = n.seq; }
  assert.equal(new Set(log).size, 1000); assert.equal(log[999], 'INV-2026-1000'); same(C.findNumberProblems(log), []);
});
test('number problems: repeats, gaps and bad text are reported', () => {
  const p = C.findNumberProblems(['INV-2026-0001', 'INV-2026-0003', 'INV-2026-0003', 'oops']);
  same(p.map(x => x.type + ':' + x.number).sort(), ['badformat:oops', 'gap:INV-2026-0002', 'repeat:INV-2026-0003']);
  same(C.findNumberProblems([]), []);
});

// ---- checks ----
test('checks: a good invoice has no errors', () => same(C.checkInvoice(good(), ctx), []));
test('checks: every error is one plain sentence', () => {
  const bad = { clientId: '', issueDate: '', lines: [{ sku: 'NOPE', qty: '', price: '0' }, { sku: '', qty: '3', price: '' }] };
  C.checkInvoice(bad, ctx).forEach(e => { assert.ok(e.text.length > 10); assert.doesNotMatch(e.text, /Fix:|Problem:/); });
});
test('checks: missing quantity', () => {
  const i = good(); i.lines[0].qty = ''; assert.match(texts(C.checkInvoice(i, ctx)), /Enter the quantity on line 1/);
});
test('checks: bad quantities', () => {
  ['0', '-2', '2.5', 'many', '100000'].forEach(q => { const i = good(); i.lines[0].qty = q; assert.equal(C.checkInvoice(i, ctx).length, 1, q); });
});
test('checks: unknown product, and case does not matter', () => {
  const i = good(); i.lines[0].sku = 'XX-9'; assert.match(texts(C.checkInvoice(i, ctx)), /Select a product code from the Product list on line 1 instead of "XX-9"/);
  const j = good(); j.lines[0].sku = ' aa-1 '; same(C.checkInvoice(j, ctx), []);
});
test('checks: a product with no price on the Product list is refused', () => {
  const z = good(); z.lines[0].sku = 'ZZ-0'; assert.match(texts(C.checkInvoice(z, ctx)), /in Admin/);
  const ok = good(); ok.lines[0].price = '0.01'; same(C.checkInvoice(ok, ctx), []); // a typed price is ignored
});
test('tax invoice for a local customer: VAT per line, summed', () => {
  const i = { clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '10', price: '' }, { sku: 'CC-3', qty: '7', price: '' }, { sku: 'DD-4', qty: '2', price: '' }] };
  const inv = C.buildInvoice(i, ctx, 'INV-2026-0100');
  assert.equal(inv.docType, 'VAT invoice'); assert.equal(inv.dueDate, '2027-01-13');
  same(inv.lines.map(l => [l.net, l.vat]), [[620, 124], [840, 42], [700, 0]]);
  same(inv.totals, { net: 2160, vat: 166, gross: 2326 });
  same(inv.vatSummary.map(r => r.ratePct), [20, 5, 0]);
  assert.equal(inv.totals.net + inv.totals.vat, inv.totals.gross);
});
test('export invoice for EU and outside EU: no VAT, same net', () => {
  ['C2', 'C3'].forEach(id => {
    const inv = C.buildInvoice({ clientId: id, issueDate: '2026-12-14', lines: [{ sku: 'BB-2', qty: '4', price: '' }] }, ctx, 'INV-2026-0101');
    assert.equal(inv.docType, 'Export invoice'); assert.equal(inv.totals.vat, 0); assert.equal(inv.totals.gross, 1140);
  });
  assert.equal(C.buildInvoice({ clientId: 'C3', issueDate: '2026-12-14', lines: [{ sku: 'BB-2', qty: '1', price: '' }] }, ctx, 'X').dueDate, '2026-12-14');
});
test('invoice page HTML shows the number, escapes text, and differs by type', () => {
  const t = C.renderInvoiceHtml(C.buildInvoice(good(), ctx, 'INV-2026-0100'));
  assert.match(t, /VAT invoice/); assert.match(t, /INV-2026-0100/); assert.match(t, /Total VAT/); assert.match(t, /Total excl\. VAT/); assert.match(t, /Total incl\. VAT/); assert.match(t, /Amount excl\. VAT/); assert.doesNotMatch(t, /Net total|Total to pay|>Qty<|>Net<|>Code</); assert.doesNotMatch(t, /Demo build|example|Not a real/i);
  const e = C.renderInvoiceHtml(C.buildInvoice({ clientId: 'C2', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '1', price: '' }] }, ctx, 'INV-2026-0101'));
  assert.match(e, /Export invoice/); assert.match(e, /None charged/); assert.doesNotMatch(e, /VAT at/);
});

// ---- cash flow ----
const D = '2026-12-14';
const it = (id, kind, due, amount, extra) => Object.assign({ id, kind, label: id, due, amount }, extra);
test('13-day balance: hand-worked example', () => {
  const r = C.buildCashflow({ today: D, opening: 100, items: [it('a', 'in', D, 50), it('b', 'out', '2026-12-15', 120), it('c', 'in', '2026-12-26', 10)] });
  assert.equal(r.ok, true); assert.equal(r.days.length, 13);
  assert.equal(r.days[0].date, D); assert.equal(r.days[12].date, '2026-12-26');
  same(r.days.slice(0, 3).map(d => d.closingPence), [15000, 3000, 3000]);
  assert.equal(r.days[12].closingPence, 4000); assert.equal(r.endPence, 4000);
  same(r.lowest, { index: 1, date: '2026-12-15', closingPence: 3000 });
});
test('13-day balance: last day counts, day 14 is "later"', () => {
  const r = C.buildCashflow({ today: D, opening: 0, items: [it('x', 'in', '2026-12-26', 5), it('y', 'in', '2026-12-27', 9)] });
  assert.equal(r.endPence, 500); assert.equal(r.later.length, 1); assert.equal(r.later[0].id, 'y');
});
test('13-day balance: overdue is listed apart, paid items drop out', () => {
  const r = C.buildCashflow({ today: D, opening: 100, items: [it('late', 'in', '2026-12-13', 70), it('lateout', 'out', '2026-12-01', 30), it('paid', 'out', '2026-12-15', 99, { paid: true }), it('ok', 'out', '2026-12-16', 10)] });
  same(r.overdue.map(o => o.id), ['lateout', 'late']); assert.equal(r.overdueInPence, 7000); assert.equal(r.overdueOutPence, 3000);
  assert.equal(r.endPence, 9000); assert.equal(r.days.every(d => d.items.every(i => i.id !== 'paid' && i.id !== 'late')), true);
});
test('13-day balance: due today is not overdue', () => {
  const r = C.buildCashflow({ today: D, opening: 0, items: [it('t', 'in', D, 5)] }); assert.equal(r.overdue.length, 0); assert.equal(r.days[0].inPence, 500);
});
test('13-day balance: below zero is flagged and first lowest wins a tie', () => {
  const r = C.buildCashflow({ today: D, opening: 10, items: [it('o', 'out', '2026-12-15', 50)] });
  assert.equal(r.goesBelowZero, true); assert.equal(r.lowest.closingPence, -4000); assert.equal(r.lowest.index, 1);
  const flat = C.buildCashflow({ today: D, opening: 10, items: [] }); assert.equal(flat.lowest.index, 0); assert.equal(flat.goesBelowZero, false);
});
test('13-day balance: opening can be typed with a pound sign, minus or commas; junk is refused', () => {
  assert.equal(C.buildCashflow({ today: D, opening: '£1,250.50', items: [] }).openingPence, 125050);
  assert.equal(C.buildCashflow({ today: D, opening: '-200', items: [] }).days[0].closingPence, -20000);
  ['', 'lots', null, undefined, '12.345'].forEach(v => { const r = C.buildCashflow({ today: D, opening: v, items: [] }); assert.equal(r.ok, false, String(v)); assert.doesNotMatch(r.problems[0], /Fix:|Problem:/); });
  assert.equal(C.buildCashflow({ today: 'soon', opening: 1, items: [] }).ok, false);
});
test('13-day balance: bad items are left out with a plain message, others still count', () => {
  const r = C.buildCashflow({ today: D, opening: 0, items: [it('nodate', 'in', '', 5), it('zero', 'out', D, 0), it('neg', 'in', D, -5), it('text', 'in', D, 'abc'), it('fine', 'in', D, 5), it('uk', 'in', '15/12/2026', 1)] });
  assert.equal(r.problems.length, 4); r.problems.forEach(p => assert.doesNotMatch(p, /Fix:|Problem:/)); assert.equal(r.endPence, 600);
});
test('13-day balance: check marks travel with the item and amounts are still counted', () => {
  const r = C.buildCashflow({ today: D, opening: 0, items: [it('c', 'out', D, 5, { check: true })] });
  assert.equal(r.days[0].items[0].check, true); assert.equal(r.endPence, -500);
});
test('13-day balance: crossing the clock change gives 13 distinct, consecutive days', () => {
  const r = C.buildCashflow({ today: '2026-03-22', opening: 0, items: [] });
  assert.equal(r.days[7].date, '2026-03-29'); assert.equal(new Set(r.days.map(d => d.date)).size, 13); assert.equal(r.days[12].date, '2026-04-03');
});
test('13-day balance: closing equals opening plus in minus out (many random items)', () => {
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const items = []; for (let i = 0; i < 200; i++) items.push(it('i' + i, rnd() < .5 ? 'in' : 'out', C.addDays(D, Math.floor(rnd() * 20) - 3), (Math.floor(rnd() * 100000) / 100 + 0.01).toFixed(2)));
  const r = C.buildCashflow({ today: D, opening: '1000', items });
  const inWin = r.days.reduce((s, d) => s + d.inPence - d.outPence, 0);
  assert.equal(r.endPence, 100000 + inWin); assert.equal(r.days.reduce((m, d) => Math.min(m, d.closingPence), Infinity), r.lowest.closingPence);
});

test('line amount (excl. VAT) and VAT rate match the invoice, never a wrong number', () => {
  ['C1', 'C2', 'C3'].forEach(id => {
    [['AA-1', '10', ''], ['BB-2', '4', ''], ['CC-3', '7', ''], ['DD-4', '3', '']].forEach(([sku, qty, price]) => {
      const ln = { sku, qty, price };
      const inv = C.buildInvoice({ clientId: id, issueDate: '2026-12-14', lines: [ln] }, ctx, 'X');
      assert.equal(C.lineAmountPence(ln, ctx), inv.lines[0].net, id + ' ' + sku);
      assert.equal(C.lineVatRatePct(sku, ctx, id), inv.lines[0].ratePct, id + ' ' + sku + ' rate');
    });
  });
  const ln = { sku: 'AA-1', qty: '10', price: '' };
  assert.equal(C.lineVatRatePct('AA-1', ctx, ''), 20, 'no customer: the product rate');
  assert.equal(C.lineVatRatePct('NOPE', ctx, 'C1'), null, 'unknown product');
  assert.equal(C.lineAmountPence({ sku: 'NOPE', qty: '1', price: '' }, ctx), null, 'unknown product');
  assert.equal(C.lineAmountPence({ sku: 'AA-1', qty: '', price: '' }, ctx), null, 'no quantity');
  assert.ok(C.lineAmountPence(ln, ctx) > 0);
});

/* ---------- payments, ageing, VAT return, sales, month end, price import ---------- */
const mk = (clientId, issue, lines, no) => C.buildInvoice({ clientId, issueDate: issue, lines }, ctx, no);
// C1 UK 30 days, C2 Germany 14 days, C3 USA on receipt
const invA = mk('C1', '2026-10-01', [{ sku: 'AA-1', qty: '1000', price: '' }], 'INV-2026-0001');           // net 620.00 VAT 124.00 gross 744.00 due 2026-10-31
const invB = mk('C1', '2026-11-20', [{ sku: 'BB-2', qty: '100', price: '' }, { sku: 'CC-3', qty: '100', price: '' }], 'INV-2026-0002'); // net 285.00+120.00, VAT 57.00+6.00
const invC = mk('C2', '2026-12-02', [{ sku: 'AA-1', qty: '10', price: '' }], 'INV-2026-0003');             // export, 6.20 no VAT, due 2026-12-16
const invD = mk('C3', '2026-12-10', [{ sku: 'DD-4', qty: '2', price: '' }], 'INV-2026-0004');               // export on receipt, 7.00
const allInv = [invA, invB, invC, invD];

test('payments: status, partial payments and what is still owed', () => {
  assert.equal(invA.totals.gross, 74400);
  assert.equal(C.paymentStatus(invA, []), 'Unpaid');
  const p1 = { id: 'PAY-2026-0001', invoice: invA.number, date: '2026-11-05', amountPence: 20000, method: 'Bank transfer' };
  assert.equal(C.outstandingPence(invA, [p1]), 54400); assert.equal(C.paymentStatus(invA, [p1]), 'Part paid');
  const p2 = { id: 'PAY-2026-0002', invoice: invA.number, date: '2026-11-20', amountPence: 54400, method: 'Cheque' };
  assert.equal(C.outstandingPence(invA, [p1, p2]), 0); assert.equal(C.paymentStatus(invA, [p1, p2]), 'Paid');
  assert.equal(C.paidPence('INV-2026-0002', [p1, p2]), 0, 'other invoices are not touched');
});
test('payments: checks with plain messages', () => {
  const t = x => texts(C.checkPayment(x, allInv, [], '2026-12-14'));
  const ok = { invoice: invA.number, date: '2026-12-14', amount: '200.00', method: 'Bank transfer' };
  same(C.checkPayment(ok, allInv, [], '2026-12-14'), []);
  assert.match(t(Object.assign({}, ok, { invoice: '' })), /Select the invoice/);
  assert.match(t(Object.assign({}, ok, { invoice: 'INV-9' })), /from the Invoices list/);
  assert.match(t(Object.assign({}, ok, { date: '' })), /Enter a real payment date/);
  assert.match(t(Object.assign({}, ok, { date: '2026-12-20' })), /earlier day as the payment date/);
  assert.match(t(Object.assign({}, ok, { date: '2026-09-01' })), /on or after the invoice date/);
  assert.match(t(Object.assign({}, ok, { amount: '' })), /Enter the amount received/);
  assert.match(t(Object.assign({}, ok, { amount: 'abc' })), /Enter the amount received as a number, like 250\.00/);
  assert.match(t(Object.assign({}, ok, { amount: '0' })), /above zero/);
  assert.match(t(Object.assign({}, ok, { amount: '744.01' })), /£744\.00 or less/);
  same(C.checkPayment(Object.assign({}, ok, { amount: '744.00' }), allInv, [], '2026-12-14'), []);
  assert.match(t(Object.assign({}, ok, { method: '' })), /Select how the money was paid/);
});
test('payments: a partial payment leaves the rest owed, and the last part cannot be overpaid', () => {
  const pays = [];
  const first = { invoice: invA.number, date: '2026-12-01', amount: '300.00', method: 'Card' };
  same(C.checkPayment(first, allInv, pays, '2026-12-14'), []); pays.push(C.buildPayment(first, pays));
  assert.equal(pays[0].id, 'PAY-2026-0001'); assert.equal(pays[0].amountPence, 30000);
  assert.equal(C.outstandingPence(invA, pays), 44400);
  const second = { invoice: invA.number, date: '2026-12-02', amount: '444.01', method: 'Card' };
  assert.match(texts(C.checkPayment(second, allInv, pays, '2026-12-14')), /£444\.00 or less/);
  second.amount = '444.00'; same(C.checkPayment(second, allInv, pays, '2026-12-14'), []); pays.push(C.buildPayment(second, pays));
  assert.equal(pays[1].id, 'PAY-2026-0002'); assert.equal(C.paymentStatus(invA, pays), 'Paid');
  assert.match(texts(C.checkPayment(second, allInv, pays, '2026-12-14')), /is paid in full/);
});
test('ageing: bands by days past the due date, using what is still owed', () => {
  // today 2026-12-14. A due 31 Oct = 44 days late (31-60). B due 20 Dec = not yet due. C due 16 Dec = not yet due. D due 10 Dec = 4 days late (0-30).
  const pay = [{ id: 'PAY-2026-0001', invoice: invA.number, date: '2026-11-10', amountPence: 24400, method: 'Bank transfer' }];
  const ag = C.buildAgeing(allInv, pay, '2026-12-14');
  assert.equal(ag.bands['31-60'].count, 1); assert.equal(ag.bands['31-60'].pence, 50000, 'part paid: only the rest is aged');
  assert.equal(ag.bands['1-30'].count, 1); assert.equal(ag.bands['1-30'].pence, 700);
  assert.equal(ag.bands['61-90'].count + ag.bands['90+'].count, 0);
  assert.equal(ag.bands['current'].count, 2); assert.equal(ag.bands['current'].pence, 46800 + 620);
  assert.equal(ag.totalPence, 50000 + 700 + ag.bands['current'].pence);
  assert.equal(ag.rows[0].number, invA.number, 'oldest first');
});
test('ageing: edges of the bands, paid invoices left out', () => {
  const mkDue = (days) => ({ number: 'X' + days, issueDate: '2026-01-01', dueDate: C.addDays('2026-12-14', -days), client: { id: 'C1', name: 'K' }, totals: { gross: 1000 }, lines: [] });
  const set = [mkDue(-1), mkDue(0), mkDue(30), mkDue(31), mkDue(60), mkDue(61), mkDue(1), mkDue(90), mkDue(91), mkDue(400)];
  const ag = C.buildAgeing(set, [], '2026-12-14');
  const band = n => ag.rows.find(r => r.number === 'X' + n).band;
  assert.equal(band(-1), 'current'); assert.equal(band(0), 'current', 'due today is not yet overdue'); assert.equal(band(1), '1-30'); assert.equal(band(30), '1-30'); assert.equal(band(31), '31-60');
  assert.equal(band(60), '31-60'); assert.equal(band(61), '61-90'); assert.equal(band(90), '61-90'); assert.equal(band(91), '90+'); assert.equal(band(400), '90+');
  const paid = [{ id: 'PAY-2026-0001', invoice: 'X61', date: '2026-12-01', amountPence: 1000, method: 'Cash' }];
  assert.equal(C.buildAgeing(set, paid, '2026-12-14').rows.some(r => r.number === 'X61'), false, 'paid in full is not listed');
  assert.equal(C.buildAgeing([], [], '2026-12-14').totalPence, 0);
});
test('VAT return: VAT on sales by rate for the month, overseas sales apart', () => {
  const nov = C.buildVatSummary(allInv, '2026-11');
  assert.equal(nov.invoiceCount, 1);
  same(nov.byRate.map(r => [r.ratePct, r.net, r.vat]), [[20, 28500, 5700], [5, 12000, 600]]);
  assert.equal(nov.totalNetPence, 40500); assert.equal(nov.totalVatPence, 6300); assert.equal(nov.totalGrossPence, 46800);
  const dec = C.buildVatSummary(allInv, '2026-12');
  assert.equal(dec.invoiceCount, 2); assert.equal(dec.byRate.length, 0); assert.equal(dec.overseasNetPence, 620 + 700);
  assert.equal(dec.totalVatPence, 0);
  const oct = C.buildVatSummary(allInv, '2026-10');
  assert.equal(oct.totalNetPence, 62000); assert.equal(oct.totalVatPence, 12400);
  assert.equal(C.buildVatSummary(allInv, '2027-01').invoiceCount, 0);
});
test('VAT return: matches the sum of the invoice VAT lines (rounding done per line)', () => {
  const x = mk('C1', '2026-12-05', [{ sku: 'AA-1', qty: '1', price: '' }], 'INV-2026-0009');
  // 62p at 20% is 12p (half up), so VAT is rounded on each line, then added
  const v = C.buildVatSummary([x, x], '2026-12');
  assert.equal(v.totalVatPence, 2 * x.totals.vat); assert.equal(v.byRate[0].vat, 24);
});
test('sales by customer and by product', () => {
  const s = C.buildSalesBy(allInv, '2026-12');
  same(s.byClient.map(c => [c.id, c.netPence]), [['C3', 700], ['C2', 620]]);
  same(s.byProduct.map(p => [p.sku, p.qty, p.netPence]), [['DD-4', 2, 700], ['AA-1', 10, 620]]);
  const all = C.buildSalesBy(allInv, null);
  assert.equal(all.totalNetPence, 62000 + 40500 + 620 + 700);
  assert.equal(all.byClient[0].id, 'C1'); assert.equal(all.byClient[0].invoices, 2);
});
test('month-end pack: ready or check for each item', () => {
  const me = C.buildMonthEnd({ month: '2026-12', today: '2026-12-14', invoices: allInv, payments: [], bills: [{ id: 'B1', due: '2026-12-20', check: true }, { id: 'B2', due: '2026-12-22', check: false }, { id: 'B3', due: '2027-01-02', check: true }], clients });
  const row = n => me.rows.find(r => r.item === n);
  assert.equal(row('Sales invoices generated').status, 'Ready'); assert.match(row('Sales invoices generated').detail, /2 invoices/);
  assert.equal(row('Supplier invoices').status, 'Check'); assert.match(row('Supplier invoices').detail, /2 invoices due this month/);
  assert.match(row('Supplier invoices').note, /^/);
  assert.equal(row('Customer details').status, 'Check'); assert.match(row('Customer details').note, /Blank Co/);
  assert.equal(row('Aged debtors').status, 'Ready');
  assert.equal(me.total, 8); assert.equal(me.ready, me.rows.filter(r => r.status === 'Ready').length);
  const old = mk('C1', '2026-08-01', [{ sku: 'AA-1', qty: '10', price: '' }], 'INV-2026-0000');
  const me2 = C.buildMonthEnd({ month: '2026-12', today: '2026-12-14', invoices: allInv.concat([old]), payments: [], bills: [], clients: clients.slice(0, 3) });
  assert.equal(me2.rows.find(r => r.item === 'Aged debtors').status, 'Check'); assert.match(me2.rows.find(r => r.item === 'Aged debtors').note, /over 60 days overdue/);
  assert.equal(me2.rows.find(r => r.item === 'Customer details').status, 'Ready');
});
test('reminder text is a plain draft, firmer after 30 days', () => {
  const soft = C.reminderText(invD, 700, '2026-12-14', 'Linden and Moss Supplies');
  assert.match(soft.subject, /^Reminder: invoice INV-2026-0004/); assert.match(soft.body, /This is a reminder/); assert.match(soft.body, /£7\.00/);
  const firm = C.reminderText(invA, 50000, '2026-12-14', 'Linden and Moss Supplies');
  assert.match(firm.subject, /^Overdue: /); assert.match(firm.body, /44 days overdue/); assert.match(firm.body, /Thank you for the payment already made\. The amount still owed is £500\.00/);
  assert.doesNotMatch(firm.body + soft.body, /—|delve|unlock|leverage|seamless|robust/);
});

const HEAD = 'Product code,Name,Category,Size,Colour,Unit price,VAT rate\n';
const cats = ['Boxes', 'Bags', 'Ribbon', 'Paper', 'Labels', 'Craft'];
test('price import: a clean list passes', () => {
  const r = C.checkPriceList(HEAD + 'BX-NEW-1,Mailer box,Boxes,10 x 10 cm,White,0.80,20\nBG-NEW-2,"Bag, small",Bags,A5,Red,0.25,20\n', cats);
  assert.equal(r.ok, true); assert.equal(r.problems.length, 0); assert.equal(r.rows.length, 2);
  assert.equal(r.rows[1].name, 'Bag, small'); assert.equal(r.rows[1].pricePence, 25); assert.equal(r.rows[0].vatRate, 20);
  assert.equal(C.checkPriceList(HEAD.replace(/,/g, '\t') + 'BX-T-1\tTab box\tBoxes\tA4\tBlack\t1.5\t20%', cats).ok, true, 'tabs (pasted from a sheet) and 20% are fine');
});
test('price import: each data check gives a plain message and blocks approval', () => {
  const run = rows => C.checkPriceList(HEAD + rows, cats);
  let r = run('BX-A,Box,Boxes,S,Red,1.00,20\nbx-a,Box again,Boxes,S,Red,1.00,20\n');
  assert.equal(r.ok, false); assert.match(texts(r.problems), /Enter the code bx-a on one line only \(it is on lines 2 and 3\)/);
  r = run('BX-B,Box,Boxes,S,Red,1.00,\n'); assert.match(texts(r.problems), /Enter the VAT rate on line 2/);
  r = run('BX-C,Box,Boxes,S,Red,0,20\nBX-D,Box,Boxes,S,Red,-1.50,20\nBX-E,Box,Boxes,S,Red,abc,20\nBX-F,Box,Boxes,S,Red,,20\n');
  assert.match(texts(r.problems), /Enter a unit price above zero on line 2/); assert.match(texts(r.problems), /Enter a unit price above zero on line 3/);
  assert.match(texts(r.problems), /Enter the unit price on line 4, like 4\.50/); assert.match(texts(r.problems), /Enter the unit price before VAT on line 5/);
  r = run('BX-G,Box,Gadgets,S,Red,1.00,20\n'); assert.match(texts(r.problems), /Select a category on line 2 from/);
  r = run('BX-H,Box <b>,Boxes,S,Red,1.00,20\nBX I,Box,Boxes,S,Red,1.00,20\nBX-J,Bo\u0007x,Boxes,S,Red,1.00,20\nBX-K,Box ☃,Boxes,S,Red,1.00,20\n');
  assert.match(texts(r.problems), /Enter the name on line 2 without the unsupported character \("<"\)/);
  assert.match(texts(r.problems), /Enter a code on line 3 with letters, numbers and hyphens only/);
  assert.match(texts(r.problems), /Enter the name on line 4 without the unsupported character \(a hidden control character\)/);
  assert.match(texts(r.problems), /Enter the name on line 5 without the unsupported character \("☃"\)/);
  r = run('BX-L,Box,Boxes,S,Red,1.00,150\nBX-M,,Boxes,S,Red,1.00,20\n,Box,Boxes,S,Red,1.00,20\n');
  assert.match(texts(r.problems), /Enter a VAT rate between 0 and 100 on line 2/); assert.match(texts(r.problems), /Enter a name for .* on line 3/); assert.match(texts(r.problems), /Enter the product code on line 4/);
  r = run('BX-N,Box,Gadgets,S,Red,0,\n'); assert.equal(r.problems.length, 3, 'every problem on a line is listed'); assert.equal(r.rows.length, 0);
  assert.match(texts(C.checkPriceList('', cats).problems), /Enter the price list with its heading row/);
  assert.match(texts(C.checkPriceList('Code,Name\nA,B\n', cats).problems), /Enter this heading row at the top of the list/);
  assert.match(texts(C.checkPriceList(HEAD, cats).problems), /Enter at least one product line/);
});
test('price import: bad lines do not reach the products, good lines add and update', () => {
  const list = [{ sku: 'BX-A', name: 'Old', pricePence: 100, vatRate: 20, category: 'Boxes', size: 'S', colour: 'Red' }];
  const r = C.checkPriceList(HEAD + 'bx-a,New name,Boxes,M,Red,1.50,20\nBX-B,Second,Bags,M,Red,2.00,5\n', cats);
  assert.equal(r.ok, true);
  const out = C.applyPriceList(list, r.rows);
  assert.equal(out.added, 1); assert.equal(out.updated, 1); assert.equal(out.products.length, 2);
  assert.equal(out.products[0].name, 'New name'); assert.equal(out.products[0].pricePence, 150); assert.equal(list[0].name, 'Old', 'the old list is not changed in place');
});

test('image file checks: type and size', () => {
  const ok = { name: 'a.jpg', type: 'image/jpeg', size: 1000 };
  same(C.checkImageFile(ok), []);
  same(C.checkImageFile({ name: 'B.PNG', type: 'image/png', size: 2 * 1024 * 1024 }), []);
  assert.match(C.checkImageFile({ name: 'a.gif', type: 'image/gif', size: 10 })[0], /as a \.jpg or \.png/);
  assert.match(C.checkImageFile({ name: 'a.jpg', type: 'application/pdf', size: 10 })[0], /as a \.jpg or \.png/);
  assert.match(C.checkImageFile({ name: 'big.jpg', type: 'image/jpeg', size: 2 * 1024 * 1024 + 1 })[0], /2 MB or smaller/);
  assert.match(C.checkImageFile({ name: 'e.png', type: 'image/png', size: 0 })[0], /is empty/);
});
test('price list images: matched by file name, with checks for missing, wrong type and unmatched files', () => {
  const cats = C.PRODUCT_CATEGORIES, H = 'Product code,Name,Category,Size,Colour,Unit price,VAT rate,Image\n';
  const f = (name, type, size) => ({ name, type: type || 'image/jpeg', size: size || 500 });
  // all match (case does not matter)
  let r = C.checkPriceList(H + 'BX-A,Box,Boxes,M,Red,1.50,20,bx-a.JPG\nBX-B,Box two,Boxes,M,Red,2.00,20,\n', cats, [f('BX-A.jpg')]);
  assert.equal(r.ok, true); assert.equal(r.rows[0].image, 'bx-a.JPG'); assert.equal(r.rows[1].image, ''); assert.equal(r.hasImages, true);
  // image named in a row but not added
  r = C.checkPriceList(H + 'BX-A,Box,Boxes,M,Red,1.50,20,BX-A.jpg\n', cats, []);
  assert.equal(r.ok, false); assert.equal(r.problems[0].kind, 'image'); assert.match(r.problems[0].text, /Select the image file BX-A\.jpg with Add product images for line 2/);
  // wrong type and too big
  r = C.checkPriceList(H + 'BX-A,Box,Boxes,M,Red,1.50,20,BX-A.gif\nBX-B,Box two,Boxes,M,Red,2.00,20,BX-B.jpg\n', cats, [f('BX-A.gif', 'image/gif'), f('BX-B.jpg', 'image/jpeg', 3 * 1024 * 1024)]);
  same(r.problems.map(p => p.kind), ['image', 'image']); assert.match(r.problems[0].text, /as a \.jpg or \.png/); assert.match(r.problems[1].text, /2 MB or smaller/);
  // an added image that no row names
  r = C.checkPriceList(H + 'BX-A,Box,Boxes,M,Red,1.50,20,\n', cats, [f('SPARE.png', 'image/png')]);
  assert.equal(r.ok, false); assert.match(r.problems[0].text, /exact file name SPARE\.png/);
  // images without an Image column: all unmatched
  r = C.checkPriceList('Product code,Name,Category,Size,Colour,Unit price,VAT rate\nBX-A,Box,Boxes,M,Red,1.50,20\n', cats, [f('BX-A.jpg')]);
  assert.equal(r.ok, false);
  // no images at all: nothing about images
  r = C.checkPriceList('Product code,Name,Category,Size,Colour,Unit price,VAT rate\nBX-A,Box,Boxes,M,Red,1.50,20\n', cats);
  assert.equal(r.ok, true); assert.equal(r.hasImages, false);
});
test('apply price list: images are stored on the product and kept when a later import has none', () => {
  const cats = C.PRODUCT_CATEGORIES, H = 'Product code,Name,Category,Size,Colour,Unit price,VAT rate,Image\n';
  const r = C.checkPriceList(H + 'BX-A,Box,Boxes,M,Red,1.50,20,BX-A.jpg\n', cats, [{ name: 'BX-A.jpg', type: 'image/jpeg', size: 10 }]);
  let out = C.applyPriceList([], r.rows, { 'bx-a.jpg': 'data:image/jpeg;base64,AAAA' });
  assert.equal(out.products[0].image, 'data:image/jpeg;base64,AAAA');
  const r2 = C.checkPriceList(H + 'BX-A,Box,Boxes,M,Red,1.60,20,\n', cats);
  out = C.applyPriceList(out.products, r2.rows);
  assert.equal(out.products[0].image, 'data:image/jpeg;base64,AAAA'); assert.equal(out.products[0].pricePence, 160);
});

/* ---------- access ---------- */
const USERS = [
  { name: 'Hannah Linden', email: 'hannah.linden@example.com', role: 'owner', status: 'Active', lastActive: '' },
  { name: 'Sam Moss', email: 'sam.moss@example.com', role: 'clerk', status: 'Active', lastActive: '' },
  { name: 'R. Patel', email: 'r.patel@example.com', role: 'accountant', status: 'Active', lastActive: '' },
  { name: 'Jo Reeve', email: 'jo.reeve@example.com', role: 'clerk', status: 'Removed', lastActive: '' }
];
test('access: each role sees only its own tabs', () => {
  const ALL = Array.from(C.ALL_TABS).concat(['users', 'settings']); const tabsFor = e => ALL.filter(t => C.authorise(USERS, e, { tab: t }).ok);
  same(tabsFor('hannah.linden@example.com'), ALL);
  same(tabsFor('sam.moss@example.com'), ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue']);
  same(tabsFor('r.patel@example.com'), ['cash', 'salesby', 'ageing', 'vat', 'pack']);
});
test('access: the accountant is read only; the clerk has no reports', () => {
  assert.equal(C.authorise(USERS, 'r.patel@example.com', 'issueInvoice').ok, false);
  assert.equal(C.authorise(USERS, 'r.patel@example.com', 'recordPayment').ok, false);
  assert.equal(C.authorise(USERS, 'r.patel@example.com', 'downloadPack').ok, true);
  assert.equal(C.authorise(USERS, 'r.patel@example.com', 'emailPack').ok, true);
  assert.equal(C.authorise(USERS, 'sam.moss@example.com', 'viewReports').ok, false);
  assert.equal(C.authorise(USERS, 'sam.moss@example.com', 'manageUsers').ok, false);
  assert.equal(C.authorise(USERS, 'sam.moss@example.com', 'issueInvoice').ok, true);
  assert.equal(C.authorise(USERS, 'sam.moss@example.com', { tab: 'pack' }).message, "You don't have access to this. Ask your admin.");
});
test('access: a removed or unknown person is locked out', () => {
  assert.equal(C.authorise(USERS, 'jo.reeve@example.com', 'issueInvoice').ok, false);
  assert.equal(C.authorise(USERS, 'jo.reeve@example.com', 'issueInvoice').reason, 'removed');
  assert.equal(C.authorise(USERS, 'stranger@example.com', { tab: 'issue' }).reason, 'unknown');
  assert.equal(C.authorise(USERS, '', 'issueInvoice').ok, false);
});
test('access: a role change takes effect straight away; removing locks the person out', () => {
  const r = C.changeRole(USERS, 'sam.moss@example.com', 'accountant');
  assert.ok(r.ok); assert.equal(C.authorise(r.users, 'sam.moss@example.com', 'issueInvoice').ok, false); assert.equal(C.authorise(r.users, 'sam.moss@example.com', { tab: 'pack' }).ok, true);
  assert.equal(C.authorise(USERS, 'sam.moss@example.com', 'issueInvoice').ok, true, 'the old list is not changed');
  const d = C.removeUser(USERS, 'sam.moss@example.com'); assert.ok(d.ok); assert.equal(C.authorise(d.users, 'sam.moss@example.com', { tab: 'issue' }).ok, false);
});
test('access: the last Owner cannot be removed or demoted', () => {
  const a = C.removeUser(USERS, 'hannah.linden@example.com'), b = C.changeRole(USERS, 'hannah.linden@example.com', 'clerk');
  assert.equal(a.ok, false); assert.equal(b.ok, false); assert.match(a.problems[0], /Select another person as an Owner/);
});
test('access: invite checks and a new person starts as Invited (not active)', () => {
  assert.equal(C.checkInvite(USERS, { name: '', email: 'nope', role: '' }).length, 3);
  assert.match(C.checkInvite(USERS, { name: 'A', email: 'sam.moss@example.com', role: 'clerk' })[0], /already on the list/);
  const r = C.inviteUser(USERS, { name: 'Pat Reed', email: 'pat.reed@example.com', role: 'clerk' });
  assert.ok(r.ok); assert.equal(r.users.length, 5); assert.equal(r.users[4].status, 'Invited');
  assert.equal(C.authorise(r.users, 'pat.reed@example.com', 'issueInvoice').ok, false, 'invited is not yet active');
});

/* ---------- 13-week forecast ---------- */
test('forecast: 13 weekly columns starting today; week 13 ends 14 Mar 2027', () => {
  const r = C.buildWeekly({ today: '2026-12-14', opening: '600', items: [] });
  assert.ok(r.ok); assert.equal(r.weeks.length, 13); assert.equal(r.weeks[0].start, '2026-12-14'); assert.equal(r.weeks[0].end, '2026-12-20'); assert.equal(r.endDate, '2027-03-14');
});
test('forecast: receipts, payments, net, opening and closing balance roll week to week', () => {
  const r = C.buildWeekly({ today: '2026-12-14', opening: '1000', minimum: '500', items: [
    { id: 'a', kind: 'in', due: '2026-12-16', amountPence: 30000 }, { id: 'b', kind: 'out', due: '2026-12-22', amountPence: 70000 },
    { id: 'v', kind: 'out', cat: 'vat', due: '2026-12-23', amountPence: 10000 }, { id: 'o', kind: 'in', cat: 'other', due: '2026-12-30', amountPence: 5000 }] });
  const w = r.weeks; assert.equal(w[0].customers, 30000); assert.equal(w[0].closing, 130000);
  assert.equal(w[1].suppliers, 70000); assert.equal(w[1].vat, 10000); assert.equal(w[1].payments, 80000); assert.equal(w[1].opening, 130000); assert.equal(w[1].closing, 50000);
  assert.equal(w[2].otherIn, 5000); assert.equal(r.totalReceiptsPence, 35000); assert.equal(r.totalPaymentsPence, 80000); assert.equal(r.closingPence, 55000);
  assert.equal(r.openingPence + r.totalReceiptsPence - r.totalPaymentsPence, r.closingPence);
});
test('forecast: overdue customer invoices are left out; overdue supplier bills fall in week 1', () => {
  const r = C.buildWeekly({ today: '2026-12-14', opening: '1000', items: [{ id: 'c', kind: 'in', due: '2026-12-01', amountPence: 90000 }, { id: 's', kind: 'out', due: '2026-12-01', amountPence: 20000 }] });
  assert.equal(r.overdueInPence, 90000); assert.equal(r.overdueInCount, 1); assert.equal(r.weeks[0].receipts, 0); assert.equal(r.weeks[0].overdueOut, 20000); assert.equal(r.weeks[0].suppliers, 0); assert.equal(r.weeks[0].payments, 20000); assert.equal(r.overdueOutPence, 20000);
});
test('forecast: the lowest-closing block only exists when a week is below the minimum', () => {
  const items = [{ id: 'b', kind: 'out', due: '2026-12-16', amountPence: 70000 }];
  const low = C.buildWeekly({ today: '2026-12-14', opening: '600', minimum: '500', items });
  assert.ok(low.below); assert.equal(low.below.shortfallPence, 50000 - (60000 - 70000)); assert.equal(low.below.end, '2026-12-20');
  assert.equal(C.buildWeekly({ today: '2026-12-14', opening: '600', minimum: '0', items: [] }).below, null);
});
test('forecast: bad opening balance or minimum gets a plain message; paid items and later items are not counted', () => {
  assert.doesNotMatch(C.buildWeekly({ today: '2026-12-14', opening: 'x', items: [] }).problems[0], /Fix:|Problem:/);
  assert.match(C.buildWeekly({ today: '2026-12-14', opening: '1', minimum: 'abc', items: [] }).problems[0], /amount|minimum|number|Type/i);
  const r = C.buildWeekly({ today: '2026-12-14', opening: '100', items: [{ id: 'p', kind: 'in', due: '2026-12-15', amountPence: 5000, paid: true }, { id: 'l', kind: 'in', due: '2027-06-01', amountPence: 5000 }] });
  assert.equal(r.totalReceiptsPence, 0); assert.equal(r.later, 1);
});
test('forecast: the VAT payment is due 7 Feb for the quarter to 31 Dec, on sales only', () => {
  const inv = d => ({ issueDate: d, totals: { vat: 10000 } });
  const v = C.vatQuarterItem([inv('2026-10-05'), inv('2026-12-01'), inv('2026-09-30')], '2026-12-14');
  assert.equal(v.amountPence, 20000); assert.equal(v.due, '2027-02-07'); assert.equal(v.cat, 'vat'); assert.equal(C.vatQuarterItem([], '2026-12-14'), null);
});

/* ---------- life cycle: statuses, credit notes, month-end review and lock ---------- */
test('status: Generated, Part paid, Overdue, Paid and Credited', () => {
  const today = '2026-12-14';
  assert.equal(C.invoiceStatus(invC, [], today), 'Generated');
  assert.equal(C.invoiceStatus(Object.assign({}, invC, { sentAt: '2026-12-10' }), [], today), 'Sent');
  assert.equal(C.invoiceStatus(invA, [], today), 'Overdue');
  const part = { id: 'P1', invoice: invA.number, date: '2026-11-05', amountPence: 20000, method: 'Bank transfer' };
  assert.equal(C.invoiceStatus(invA, [part], today), 'Overdue');
  assert.equal(C.invoiceStatus(invC, [{ id: 'P2', invoice: invC.number, date: '2026-12-05', amountPence: 100, method: 'Cash' }], today), 'Part paid');
  assert.equal(C.invoiceStatus(invC, [{ id: 'P3', invoice: invC.number, date: '2026-12-05', amountPence: invC.totals.gross, method: 'Cash' }], today), 'Paid');
  const cn = { id: 'CN-2026-0001', invoice: invC.number, date: '2026-12-06', amountPence: invC.totals.gross, method: 'Credit note', reason: 'Wrong goods' };
  assert.equal(C.invoiceStatus(invC, [cn], today), 'Credited');
  assert.equal(C.invoiceStatus(invC, [Object.assign({}, cn, { amountPence: 100 })], today), 'Part credited');
  assert.deepEqual(Array.from(C.INVOICE_STATUSES.map(s => s.name)), ['Waiting for approval', 'Changes requested', 'Generated', 'Sent', 'Part credited', 'Part paid', 'Overdue', 'Paid', 'Credited', 'Withdrawn', 'Void']);
});
test('credit note: needs a reason and cannot be more than is owed', () => {
  const base = { invoices: allInv, payments: [], invoice: invC.number, date: '2026-12-14', amount: '1.00', reason: 'Damaged in transit' };
  const ok = C.makeCreditNote(base);
  assert.equal(ok.ok, true); assert.equal(ok.credit.pending, true); assert.equal(ok.credit.approval.status, 'Waiting');
  assert.equal(C.outstandingPence(invC, [ok.credit]), invC.totals.gross);
  const okA = C.makeCreditNote(Object.assign({}, base, { approved: true, by: 'Hannah Linden' }));
  assert.equal(okA.credit.pending, false); assert.equal(okA.credit.approval.by, 'Hannah Linden');
  assert.equal(ok.credit.method, 'Credit note'); assert.equal(ok.credit.amountPence, 100); assert.match(ok.credit.id, /^DCN-2026-0001$/); assert.equal(C.creditNoteLabel(ok.credit), 'Draft'); assert.match(okA.credit.id, /^CN-2026-0001$/); assert.equal(C.creditNoteLabel(okA.credit), 'CN-2026-0001');
  assert.match(C.makeCreditNote(Object.assign({}, base, { reason: ' ' })).problems.join(' '), /Enter a reason/);
  assert.match(C.makeCreditNote(Object.assign({}, base, { amount: '9999' })).problems.join(' '), /£6\.20 or less/);
  assert.doesNotMatch(C.makeCreditNote(Object.assign({}, base, { amount: 'x' })).problems.join(' '), /Fix:|Problem:/);
  assert.equal(C.outstandingPence(invC, [okA.credit]), invC.totals.gross - 100);
});
test('month-end: credits are kept apart from payments received', () => {
  const cn = { id: 'CN-2026-0001', invoice: invC.number, date: '2026-12-06', amountPence: 100, method: 'Credit note', reason: 'Damaged' };
  const me = C.buildMonthEnd({ month: '2026-12', today: '2026-12-14', invoices: allInv, payments: [cn], bills: [], clients, adjustments: [{ month: '2026-12', amountPence: -500, reason: 'Bank fee', date: '2026-12-14' }] });
  assert.match(me.rows.find(r => r.item === 'Payments received').detail, /^0 payments/);
  const row = me.rows.find(r => r.item === 'Credit notes and adjustments');
  assert.match(row.detail, /1 credit note, £1.00; 1 adjustment, -£5.00/); assert.equal(row.status, 'Ready');
});
test('month-end: review, lock and adjustment need the right things', () => {
  const me = { total: 7, ready: 6 };
  const r1 = C.reviewPack({ month: '2026-11', me, by: 'R. Patel', today: '2026-12-14', reviews: {}, note: '' });
  assert.equal(r1.ok, false); assert.doesNotMatch(r1.problems[0], /Fix:|Problem:/);
  const r2 = C.reviewPack({ month: '2026-11', me, by: 'R. Patel', today: '2026-12-14', reviews: {}, note: 'Checked with supplier' });
  assert.equal(r2.ok, true); assert.equal(r2.reviews['2026-11'].by, 'R. Patel');
  assert.equal(C.reviewPack({ month: '2026-11', me, by: 'x', today: '2026-12-15', reviews: r2.reviews, note: 'x' }).ok, false);
  assert.match(C.lockProblem(r2.reviews, '2026-11-30'), /locked/);
  assert.equal(C.lockProblem(r2.reviews, '2026-12-01'), '');
  assert.equal(C.makeAdjustment({ month: '2026-11', amount: '10', reason: '' }).ok, false);
  assert.equal(C.makeAdjustment({ month: '2026-11', amount: '-10.00', reason: 'Bank fee', date: '2026-12-14' }).adjustment.amountPence, -1000);
});
test('life cycle roles: owner and accountant review; only owner adjusts; clerk credits', () => {
  const U = [{ name: 'a', email: 'a@example.com', role: 'owner', status: 'Active' }, { name: 'b', email: 'b@example.com', role: 'accountant', status: 'Active' }, { name: 'c', email: 'c@example.com', role: 'clerk', status: 'Active' }];
  const ok = (e, w) => C.authorise(U, e, w).ok;
  assert.equal(ok('a@example.com', 'reviewPack'), true); assert.equal(ok('b@example.com', 'reviewPack'), true); assert.equal(ok('c@example.com', 'reviewPack'), false);
  assert.equal(ok('a@example.com', 'adjustPack'), true); assert.equal(ok('b@example.com', 'adjustPack'), false);
  assert.equal(ok('c@example.com', 'creditNote'), true); assert.equal(ok('b@example.com', 'creditNote'), false);
});

/* ---------- report periods ---------- */
test('periods: this and last month, quarter, year for 14 Dec 2026', () => {
  const p = k => C.periodRange(k, '2026-12-14');
  assert.deepEqual([p('thisMonth').from, p('thisMonth').to], ['2026-12-01', '2026-12-31']); assert.equal(p('thisMonth').label, 'December 2026');
  assert.deepEqual([p('lastMonth').from, p('lastMonth').to], ['2026-11-01', '2026-11-30']);
  assert.deepEqual([p('thisQuarter').from, p('thisQuarter').to], ['2026-10-01', '2026-12-31']); assert.match(p('thisQuarter').label, /^Q4 2026 \(Oct to Dec 2026\)$/);
  assert.deepEqual([p('lastQuarter').from, p('lastQuarter').to], ['2026-07-01', '2026-09-30']);
  assert.deepEqual([p('thisYear').from, p('thisYear').to], ['2026-01-01', '2026-12-31']);
  assert.equal(p('nonsense').ok, false);
});
test('periods: January looks back into the old year; leap February', () => {
  assert.deepEqual([C.periodRange('lastMonth', '2027-01-10').from, C.periodRange('lastMonth', '2027-01-10').to], ['2026-12-01', '2026-12-31']);
  assert.deepEqual([C.periodRange('lastQuarter', '2027-02-10').from, C.periodRange('lastQuarter', '2027-02-10').to], ['2026-10-01', '2026-12-31']);
  assert.equal(C.periodRange('custom', '2028-03-01', '2028-02-01', '2028-02-29').to, '2028-02-29');
});
test('periods: custom checks with plain messages', () => {
  assert.match(C.periodRange('custom', '2026-12-14', '', '2026-12-31').problems[0], /Enter a real From date, such as 14 Dec 2026\./);
  assert.match(C.periodRange('custom', '2026-12-14', '2026-12-31', '2026-12-01').problems[0], /on or before the To date/);
  const ok = C.periodRange('custom', '2026-12-14', '2026-10-05', '2026-11-20'); assert.equal(ok.ok, true); assert.equal(ok.label, '5 Oct 2026 to 20 Nov 2026');
});
test('periods: VAT quarters are the current and three before, and totals follow the period', () => {
  const q = C.vatQuarters('2026-12-14'); assert.deepEqual(Array.from(q.map(x => x.id)), ['2026-Q4', '2026-Q3', '2026-Q2', '2026-Q1']);
  const whole = C.buildVatSummary(allInv, { from: '2026-10-01', to: '2026-12-31' });
  const parts = ['2026-10', '2026-11', '2026-12'].map(m => C.buildVatSummary(allInv, m));
  assert.equal(whole.totalVatPence, parts.reduce((a, x) => a + x.totalVatPence, 0)); assert.equal(whole.invoiceCount, 4);
  assert.equal(C.buildVatSummary(allInv, { from: '2026-07-01', to: '2026-09-30' }).invoiceCount, 0);
  assert.equal(C.buildSalesBy(allInv, { from: '2026-11-01', to: '2026-12-01' }).totalNetPence, C.buildSalesBy(allInv, '2026-11').totalNetPence);
  assert.equal(C.buildSalesBy(allInv, { from: '2026-12-10', to: '2026-12-10' }).byClient.length, 1, 'both end dates count');
});
test('aged debtors: "as at" ignores later invoices and later payments', () => {
  const pay = [{ id: 'P1', invoice: invA.number, date: '2026-12-01', amountPence: invA.totals.gross, method: 'Cash' }];
  assert.equal(C.buildAgeing(allInv, pay, '2026-12-14').rows.some(r => r.number === invA.number), false);
  assert.equal(C.buildAgeing(allInv, pay, '2026-11-30').rows.some(r => r.number === invA.number), true, 'not yet paid on 30 Nov');
  assert.equal(C.buildAgeing(allInv, [], '2026-11-30').rows.some(r => r.number === invC.number), false, 'issued after the date');
});
test('weekdays: every date shown with a weekday matches the calendar', () => {
  assert.equal(C.weekdayOf('2026-12-14'), 'Mon'); assert.equal(C.formatUK('2026-12-14', true), 'Mon 14 Dec 2026');
  for (let n = 0; n < 800; n++) {
    const d = new Date(Date.UTC(2026, 0, 1 + n)), iso = d.toISOString().slice(0, 10);
    assert.equal(C.weekdayOf(iso), ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][d.getUTCDay()], iso);
  }
});
test('weekend dates: anything due on a Saturday or Sunday settles on the next Monday', () => {
  assert.equal(C.settleDate('2026-12-19', 'in', '2026-12-14'), '2026-12-21');   // Saturday
  assert.equal(C.settleDate('2026-12-20', 'in', '2026-12-14'), '2026-12-21');   // Sunday
  assert.equal(C.settleDate('2026-12-20', 'out', '2026-12-14'), '2026-12-21');
  assert.equal(C.settleDate('2026-12-16', 'in', '2026-12-14'), '2026-12-16');
  assert.equal(C.settleDate('2026-12-13', 'out', '2026-12-14'), '2026-12-13', 'already past: left alone');
  const r = C.buildCashflow({ settle: true, today: '2026-12-14', opening: '0', days: 14, items: [{ id: 'A', kind: 'in', due: '2026-12-19', amountPence: 1000, label: 'A' }] });
  assert.equal(r.days[7].inPence, 1000); assert.equal(r.days[5].inPence, 0);
  assert.equal(C.weekdayOf(r.days[7].date), 'Mon');
});

test('one source: the day view and the 13-week view close on the same balance', () => {
  const items = [{ id: 'c', kind: 'in', due: '2026-12-16', amountPence: 100000 }, { id: 'o', kind: 'out', due: '2026-12-01', amountPence: 118400 }, { id: 'p', kind: 'out', due: '2026-12-18', amountPence: 20000 },
    { id: 'w', kind: 'out', due: '2026-12-26', amountPence: 5000 }, { id: 'x', kind: 'in', due: '2026-12-25', amountPence: 7000 }];
  const w = C.buildWeekly({ settle: true, today: '2026-12-14', opening: '600', items });
  const d = C.buildCashflow({ settle: true, overdueSuppliers: true, today: '2026-12-14', opening: '600', items, days: 14 });
  assert.equal(d.days[6].closingPence, w.weeks[0].closing); assert.equal(d.days[13].closingPence, w.weeks[1].closing);
  assert.equal(d.days[0].items.some(i => i.overdueBill && i.amountPence === 118400), true, 'the overdue bill is its own line on day 1');
  assert.equal(w.weeks[0].overdueOut, 118400);
});
test('bank holidays: 25 and 26 Dec, 1 Jan and weekends move to the next working day', () => {
  assert.equal(C.settleDate('2026-12-25', 'in', '2026-12-14'), '2026-12-29');   // Fri holiday, Sat, Sun, Mon substitute, Tue
  assert.equal(C.settleDate('2026-12-26', 'out', '2026-12-14'), '2026-12-29');
  assert.equal(C.settleDate('2026-12-28', 'out', '2026-12-14'), '2026-12-29');
  assert.equal(C.settleDate('2027-01-01', 'in', '2026-12-14'), '2027-01-04');
  assert.equal(C.settleDate('2027-12-25', 'in', '2027-12-01'), '2027-12-29');
  assert.equal(C.settleDate('2026-12-24', 'in', '2026-12-14'), '2026-12-24');
  assert.equal(C.isWorkingDay('2026-12-29'), true); assert.equal(C.isWorkingDay('2026-12-27'), false);
});
test('VAT: Output VAT less Input VAT is Net VAT due, and the forecast uses it', () => {
  const bills = [{ date: '2026-11-10', vatPence: 5000 }, { date: '2026-09-30', vatPence: 9999 }];
  const v = C.buildVatSummary(allInv, { from: '2026-10-01', to: '2026-12-31' }, bills);
  assert.equal(v.inputVatPence, 5000); assert.equal(v.netVatDuePence, v.outputVatPence - 5000);
  const it = C.vatQuarterItem(allInv, '2026-12-14', bills); assert.equal(it.amountPence, v.netVatDuePence); assert.equal(it.due, '2027-02-07');
  assert.equal(C.vatQuarterItem(allInv, '2026-12-14', [{ date: '2026-11-10', vatPence: 99999999 }]), null, 'a refund is not a payment');
});
test('credit note: net, VAT and gross split in the same proportion as the invoice', () => {
  const r = C.makeCreditNote({ invoices: allInv, payments: [], invoice: invA.number, amount: '744.00', reason: 'Wrong goods', date: '2026-12-14' });
  assert.equal(r.credit.amountPence, 74400); assert.equal(r.credit.netPence, 62000); assert.equal(r.credit.vatPence, 12400);
  const h = C.makeCreditNote({ invoices: allInv, payments: [], invoice: invA.number, amount: '1.00', reason: 'x', date: '2026-12-14' });
  assert.equal(h.credit.netPence + h.credit.vatPence, 100);
});
test('address on the invoice page, and no tax point', () => {
  const ctx2 = Object.assign({}, ctx, { clients: ctx.clients.map(c => Object.assign({}, c, { address: '1 Test Row|Testville|TT1 1TT' })) });
  const base = { clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '10', price: '' }] };
  const html = C.renderInvoiceHtml(C.buildInvoice(base, ctx2, 'INV-2026-0100'));
  assert.match(html, /1 Test Row<br>Testville<br>TT1 1TT/); assert.match(html, /Date of issue: 14 Dec 2026/); assert.doesNotMatch(html, /Tax point|United Kingdom: Local|Early payment discount/);
});
test('lock month: only from the first day of the next month, no early locking', () => {
  const me = { total: 7, ready: 7 };
  assert.match(C.reviewPack({ month: '2026-12', me, by: 'A', today: '2026-12-14', reviews: {} }).problems[0], /Lock December 2026 from 1 Jan 2027/);
  assert.match(C.reviewPack({ month: '2026-12', me, by: 'A', today: '2026-12-31', reviews: {}, early: true, note: 'Year end' }).problems[0], /Lock December 2026 from 1 Jan 2027/);
  const ok = C.reviewPack({ month: '2026-12', me, by: 'A', today: '2027-01-01', reviews: {} }); assert.equal(ok.ok, true); assert.equal(ok.reviews['2026-12'].snapshot.total, 7);
  assert.equal(C.reviewPack({ month: '2026-11', me, by: 'A', today: '2026-12-14', reviews: {} }).ok, true, 'a past month can be locked');
  assert.match(C.lockProblem({ '2026-12': { date: '2027-01-02' } }, '2026-12-10'), /^Enter a date in an open month \(December 2026 is locked\)\.$/);
});
/* ---------- quotes, sent, void, approval, discounts, forecast sources ---------- */
test('invoice shows Delivery date, and a Tax point line only when issued more than 14 days after delivery', () => {
  const inv = C.buildInvoice(good(), ctx, 'INV-2026-0100');
  const same = C.renderInvoiceHtml(Object.assign({}, inv, { issueDate: '2026-12-14', supplyDate: '2026-11-20' }));
  assert.match(same, /Delivery date: 20 Nov 2026/); assert.doesNotMatch(same, /Date of supply/); assert.match(same, /Tax point: 20 Nov 2026/);
  const near = C.renderInvoiceHtml(Object.assign({}, inv, { issueDate: '2026-12-14', supplyDate: '2026-12-10' }));
  assert.match(near, /Delivery date: 10 Dec 2026/); assert.doesNotMatch(near, /Tax point/);
  const edge = C.renderInvoiceHtml(Object.assign({}, inv, { issueDate: '2026-12-15', supplyDate: '2026-12-01' }));
  assert.doesNotMatch(edge, /Tax point/);
  assert.doesNotMatch(C.renderInvoiceHtml(inv), /Delivery date/);
});
test('discount maths: the discount comes off the line total, not a rounded unit price (800 x 21p at 5% = 840p off)', () => {
  const st = C.cloneSettings(C.DEFAULT_SETTINGS);
  const c3 = Object.assign({}, ctx, { settings: st, products: ctx.products.concat([{ sku: 'ZZ-21', name: 'Tag', category: 'Boxes', size: '', colour: '', pricePence: 21, vatRate: 20 }]) });
  const inv = C.buildInvoice({ clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'ZZ-21', qty: '800', price: '' }] }, c3, 'X');
  const l = inv.lines[0];
  assert.equal(l.discountPct, 5); assert.equal(l.listNet, 16800); assert.equal(l.discountPence, 840); assert.equal(l.net, 15960);
  assert.equal(inv.totals.net, 15960); assert.equal(inv.totals.vat, Math.round(15960 * 0.2)); assert.equal(inv.totals.gross, inv.totals.net + inv.totals.vat);
});
test('discount rules: best single rule, shown as a Discount line with percent and reason', () => {
  const st = C.cloneSettings(C.DEFAULT_SETTINGS);
  const c2 = Object.assign({}, ctx, { settings: st, clients: ctx.clients.concat([{ id: 'C02', name: 'Marlow', email: '', terms: '14 days', country: 'United Kingdom', address: '' }]) });
  const inv = C.buildInvoice({ clientId: 'C02', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '1000', price: '' }] }, c2, 'INV-2026-0200');
  const l = inv.lines[0];
  assert.equal(l.discountPct, 10); assert.equal(l.discountReason, 'Trade discount'); assert.equal(l.listNet, 62000); assert.equal(l.net, 55800); assert.equal(l.discountPence, 6200);
  const html = C.renderInvoiceHtml(inv); assert.match(html, /Discount 10%: Trade discount/); assert.match(html, /-£62\.00/);
  const plain = C.buildInvoice({ clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '10', price: '' }] }, c2, 'X');
  assert.equal(plain.lines[0].discountPence, undefined);
  const vol = C.buildInvoice({ clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '500', price: '' }] }, c2, 'X');
  assert.equal(vol.lines[0].discountPct, 5); assert.equal(vol.lines[0].discountKind, 'volume');
  assert.equal(C.buildInvoice({ clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '499', price: '' }] }, c2, 'X').lines[0].discountPence, undefined);
  // part delivery: the volume discount qualifies on the ordered quantity (300 of 600)
  const dn = { clientId: 'C1', lines: [{ sku: 'AA-1', qty: 300 }] }, ord = { lines: [{ sku: 'AA-1', qty: 600 }] };
  const part = C.buildInvoice(C.invoiceInputFromDelivery(dn, '2026-12-14', ord), c2, 'X').lines[0];
  assert.equal(part.discountPct, 5); assert.equal(part.discountKind, 'volume');
  assert.equal(C.buildInvoice(C.invoiceInputFromDelivery(dn, '2026-12-14'), c2, 'X').lines[0].discountPence, undefined);
});
test('approval limit: owner-set, default 5,000 pounds, over it waits', () => {
  const inv = C.buildInvoice({ clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '9000', price: '' }] }, ctx, 'X');
  assert.equal(inv.totals.gross, 669600); assert.match(C.approvalReasons(inv, C.DEFAULT_SETTINGS)[0], /over the £5,000.00 limit/);
  assert.equal(C.approvalReasons(inv, { approvalThresholdPence: 900000 }).length, 0);
  const waiting = Object.assign({}, inv, { approval: { status: 'Waiting' } });
  assert.equal(C.invoiceStatus(waiting, [], '2026-12-14'), 'Waiting for approval'); assert.equal(C.reportInvoices([waiting, inv]).length, 1);
});
test('void: owner reason required, no payments, left out of reports', () => {
  const inv = C.buildInvoice(good(), ctx, 'INV-2026-0300');
  assert.match(C.voidInvoice(inv, [], ' ', 'H', '2026-12-14').problems.join(' '), /Enter a reason/);
  assert.match(C.voidInvoice(inv, [{ invoice: inv.number, amountPence: 100, method: 'Cash' }], 'x', 'H', '2026-12-14').problems.join(' '), /credit note instead/);
  const v = C.voidInvoice(inv, [], 'Wrong customer', 'Hannah', '2026-12-14'); assert.equal(v.ok, true);
  const voided = Object.assign({}, inv, { void: v.void }); assert.equal(C.invoiceStatus(voided, [], '2026-12-14'), 'Void'); assert.equal(C.reportInvoices([voided]).length, 0);
});
test('quotes: Sent expires after the valid-until date; numbers run on', () => {
  assert.equal(C.quoteStatus({ status: 'Sent', validUntil: '2026-12-10' }, '2026-12-14'), 'Expired'); assert.equal(C.quoteStatus({ status: 'Accepted', validUntil: '2026-12-10' }, '2026-12-14'), 'Accepted');
  assert.equal(C.nextQuoteNumber([{ number: 'QUO-2026-0002' }, { number: '' }], 2026), 'QUO-2026-0003'); assert.equal(C.nextQuoteNumber([], 2026), 'QUO-2026-0001');
  assert.deepEqual(Array.from(C.QUOTE_STATUSES.map(s => s.name)), ['Draft', 'Sent', 'Accepted', 'Declined', 'Expired']);
});
test('forecast: owner-set expected sales and regular costs become dated, labelled lines', () => {
  const items = C.expandAssumptions(C.DEFAULT_SETTINGS.assumptions, '2026-12-14', 13);
  assert.equal(items.filter(i => i.label === 'Rent').length, 3); assert.equal(items.filter(i => i.label === 'Wages').length, 3);
  assert.ok(items.every(i => i.cat === 'other' && /^Setting: /.test(i.src)));
  const f = C.buildWeekly({ today: '2026-12-14', opening: 600, items: items, settle: true });
  assert.ok(f.weeks.some(w => w.otherIn > 0) && f.weeks.some(w => w.otherOut > 0)); assert.equal(f.traces.length, items.length);
  f.weeks.forEach(w => assert.equal(w.closing, w.opening + w.receipts - w.payments));
  assert.equal(C.checkSettings(C.DEFAULT_SETTINGS).length, 0);
  assert.doesNotMatch(C.checkSettings({ approvalThresholdPence: 0, discountRules: [], assumptions: [] })[0], /Fix:|Problem:/);
});
test('month-end pack: December Net VAT says December only', () => {
  const me = C.buildMonthEnd({ month: '2026-12', today: '2026-12-31', invoices: allInv, payments: [], bills: [], clients });
  assert.match(me.rows.find(r => r.item === 'VAT return').detail, /^December only: /);
});

test('credit notes: an approved credit note lowers VAT return, pack VAT, sales by customer and the forecast VAT payment', () => {
  const inv = C.buildInvoice({ clientId: 'C1', issueDate: '2026-12-10', lines: [{ sku: 'AA-1', qty: '10000', price: '' }] }, ctx, 'INV-2026-0900'); // 62.00 per hundred: net 6200.00
  const cn = C.makeCreditNote({ invoices: [inv], payments: [], invoice: inv.number, date: '2026-12-12', amount: '120.00', reason: 'Returned', by: 'H', approved: true }).credit;
  assert.equal(cn.netPence, 10000); assert.equal(cn.vatPence, 2000);
  const wait = Object.assign({}, cn, { pending: true });
  const m = { from: '2026-12-01', to: '2026-12-31' };
  const a = C.buildVatSummary([inv], m, [], []), b = C.buildVatSummary([inv], m, [], [cn]), w = C.buildVatSummary([inv], m, [], [wait]);
  assert.equal(a.outputVatPence - b.outputVatPence, 2000); assert.equal(a.totalNetPence - b.totalNetPence, 10000); assert.equal(w.outputVatPence, a.outputVatPence);
  assert.equal(a.netVatDuePence - b.netVatDuePence, 2000);
  const sa = C.buildSalesBy([inv], m, []), sb = C.buildSalesBy([inv], m, [cn]);
  assert.equal(sa.totalNetPence - sb.totalNetPence, 10000); assert.equal(sa.byClient[0].netPence - sb.byClient[0].netPence, 10000);
  const va = C.vatQuarterItem([inv], '2026-12-14', [], []), vb = C.vatQuarterItem([inv], '2026-12-14', [], [cn]);
  assert.equal(va.amountPence - vb.amountPence, 2000);
  const pa = C.buildMonthEnd({ month: '2026-12', today: '2026-12-31', invoices: [inv], payments: [], bills: [], clients }), pb = C.buildMonthEnd({ month: '2026-12', today: '2026-12-31', invoices: [inv], payments: [cn], bills: [], clients });
  const vat = r => r.rows.find(x => x.item === 'VAT return').detail;
  assert.notEqual(vat(pa), vat(pb)); assert.match(vat(pb), /^December only: Output VAT £1,240.00 less|Output VAT £1,/);
});

test('roles: a person with two roles gets the combined access of both, and nothing more', () => {
  const U = [{ name: 'Priya Nair', email: 'priya@example.com', role: 'clerk, accountant', status: 'Active' }, { name: 'Hannah', email: 'h@example.com', role: 'owner', status: 'Active' }];
  const both = C.accessOf(U[0]), clerk = C.accessOf('clerk'), acct = C.accessOf('accountant');
  assert.deepEqual([...both.tabs].sort(), [...new Set([...clerk.tabs, ...acct.tabs])].sort());
  assert.deepEqual([...both.actions].sort(), [...new Set([...clerk.actions, ...acct.actions])].sort());
  assert.equal(C.authorise(U, 'priya@example.com', { tab: 'orders' }).ok, true);
  assert.equal(C.authorise(U, 'priya@example.com', { tab: 'pack' }).ok, true);
  ['users', 'settings'].forEach(t => assert.equal(C.authorise(U, 'priya@example.com', { tab: t }).ok, false, t));
  ['approve', 'voidInvoice', 'manageUsers', 'settings', 'adjustPack', 'editCash'].forEach(a => assert.equal(C.authorise(U, 'priya@example.com', a).ok, false, a));
  assert.equal(C.authorise(U, 'priya@example.com', 'reviewPack').ok, true);
  assert.equal(C.rolesLabel(U[0]), 'Accounts clerk and Accountant');
  assert.equal(C.rolesText(['accountant', 'clerk', 'nonsense', 'clerk']), 'clerk, accountant');
});
test('roles: changing and inviting with several roles, and the last owner rule still holds', () => {
  const U = [{ name: 'Hannah', email: 'h@example.com', role: 'owner, clerk', status: 'Active', lastActive: '' }, { name: 'S', email: 's@example.com', role: 'clerk', status: 'Active', lastActive: '' }];
  assert.equal(C.changeRole(U, 'h@example.com', ['clerk', 'accountant']).ok, false);
  const r = C.changeRole(U, 's@example.com', ['clerk', 'accountant']); assert.ok(r.ok); assert.equal(r.users[1].role, 'clerk, accountant');
  assert.equal(C.changeRole(U, 's@example.com', []).ok, false);
  const i = C.inviteUser(U, { name: 'N', email: 'n@example.com', role: ['accountant', 'clerk'] }); assert.ok(i.ok); assert.equal(i.users[2].role, 'clerk, accountant');
  assert.equal(C.checkInvite(U, { name: 'N', email: 'n2@example.com', role: [] }).length, 1);
  assert.equal(C.removeUser(U, 'h@example.com').ok, false);
});

test('request changes: needs a reason, keeps the number, stays out of the reports', () => {
  const approval = { status: 'Waiting', by: '', date: '', reasons: ['Price changed by hand: sample'], requestedBy: 'Sam Moss', requestedOn: '2026-12-14' };
  assert.equal(C.sendBack(approval, '   ', 'Hannah Linden', '2026-12-14').ok, false);
  assert.match(C.sendBack(approval, '', 'H', '2026-12-14').problems[0], /Enter what the clerk should change/);
  const r = C.sendBack(approval, ' Please use the list price ', 'Hannah Linden', '2026-12-14');
  assert.ok(r.ok); assert.equal(r.approval.status, 'Changes requested'); assert.equal(r.approval.reason, 'Please use the list price'); assert.equal(r.approval.requestedBy, 'Sam Moss');
  assert.equal(approval.status, 'Waiting', 'the original is not changed');
  const inv = { number: 'INV-2026-0011', totals: { gross: 100 }, dueDate: '2027-01-01', approval: r.approval };
  assert.equal(C.invoiceStatus(inv, [], '2026-12-14'), 'Changes requested');
  assert.equal(C.isHeld(inv), true); assert.equal(C.reportInvoices([inv]).length, 0);
});

test('wording: no "Fix:" or "Problem:" prefix anywhere in the code, the page or the messages', () => {
  const fs = require('fs'), path = require('path');
  ['src/Core.gs', 'src/Code.gs', 'build/page.template.html', 'build/seed.js', 'docs/index.html'].forEach(f => {
    const txt = fs.readFileSync(path.join(__dirname, '..', f), 'utf8');
    assert.doesNotMatch(txt, /\bFix:|\bProblem:/, f + ' still has a Fix: or Problem: prefix');
    assert.doesNotMatch(txt, /Fix \d+ things|to fix (before|when)/i, f + ' still has the old summary heading');
  });
});

/* ---------- the chain: numbers, orders, delivery notes ---------- */
test('document numbers: one format for every type, four digits, next one never reuses', () => {
  assert.equal(C.formatDocNumber('QUO', 2026, 1), 'QUO-2026-0001'); assert.equal(C.formatDocNumber('ORD', 2026, 12), 'ORD-2026-0012');
  assert.equal(C.formatDocNumber('DN', 2026, 123), 'DN-2026-0123'); assert.equal(C.formatDocNumber('PAY', 2027, 4), 'PAY-2027-0004'); assert.equal(C.formatDocNumber('CN', 2026, 1), 'CN-2026-0001');
  same(C.parseDocNumber('ORD', 'ORD-2026-0012'), { year: 2026, seq: 12 }); assert.equal(C.parseDocNumber('ORD', 'INV-2026-0012'), null);
  assert.equal(C.nextDocNumber('ORD', 2026, []), 'ORD-2026-0001');
  assert.equal(C.nextDocNumber('ORD', 2026, ['ORD-2026-0001', 'ORD-2026-0002', 'ORD-2025-0090']), 'ORD-2026-0003');
  assert.equal(C.nextDocNumber('ORD', 2027, ['ORD-2026-0002']), 'ORD-2027-0001');
});
test('document numbers: the check reports gaps, repeats and bad formats, and a cancelled order still holds its number', () => {
  same(C.checkDocSequence('DN', ['DN-2026-0001', 'DN-2026-0002', 'DN-2026-0003']), []);
  same(C.checkDocSequence('DN', ['DN-2026-0001', 'DN-2026-0003']), [{ type: 'gap', number: 'DN-2026-0002' }]);
  same(C.checkDocSequence('DN', ['DN-2026-0001', 'DN-2026-0001']), [{ type: 'repeat', number: 'DN-2026-0001' }]);
  same(C.checkDocSequence('DN', ['DN-2026-0002']), [{ type: 'gap', number: 'DN-2026-0001' }]);
  same(C.checkDocSequence('DN', ['X-1']), [{ type: 'badformat', number: 'X-1' }]);
  const o1 = C.buildOrder({ clientId: 'C1', lines: [{ sku: 'AA-1', qty: '10' }] }, ctx, 'ORD-2026-0001'); o1.cancelled = { date: '2026-12-14', by: 'x', reason: 'y' };
  assert.equal(C.orderStatus(o1, [], []), 'Cancelled');
  assert.equal(C.nextDocNumber('ORD', 2026, [o1.number]), 'ORD-2026-0002');
});
test('payments and credit notes take PAY and CN numbers in sequence', () => {
  let p = C.buildPayment({ invoice: 'INV-2026-0001', date: '2026-12-14', amount: '10.00', method: 'Bank transfer' }, []);
  assert.equal(p.id, 'PAY-2026-0001');
  const p2 = C.buildPayment({ invoice: 'INV-2026-0001', date: '2026-12-15', amount: '5.00', method: 'Bank transfer' }, [p, { id: 'CN-2026-0007' }]);
  assert.equal(p2.id, 'PAY-2026-0002');
  assert.equal(C.buildPayment({ invoice: 'x', date: '2027-01-02', amount: '1', method: 'Bank transfer' }, [p, p2]).id, 'PAY-2027-0001');
});
test('orders: lines copy the product name with its colour, status follows the delivery notes', () => {
  const prods = [{ sku: 'AA-1', name: 'Gift box with lid, small', colour: 'White', pricePence: 110, vatRate: 20 }];
  const c = Object.assign({}, ctx, { products: prods });
  const o = C.buildOrder({ clientId: 'C1', lines: [{ sku: 'AA-1', qty: '600' }, { sku: '', qty: '' }] }, c, 'ORD-2026-0001');
  assert.equal(o.lines.length, 1); assert.equal(o.lines[0].description, 'Gift box with lid, small, White'); assert.equal(o.number, 'ORD-2026-0001');
  assert.equal(C.orderStatus(o, [], []), 'Open');
  const d1 = C.buildDelivery(o, { lines: [{ sku: 'AA-1', qty: '300' }] }, 'DN-2026-0001', '2026-12-14');
  assert.equal(d1.status, 'Ready to despatch'); assert.equal(C.orderStatus(o, [d1], []), 'Open', 'not delivered yet');
  d1.status = 'Delivered'; assert.equal(C.orderStatus(o, [d1], []), 'Part delivered');
  same(C.orderRemaining(o, [d1]).map(r => r.remaining), [300]);
  const d2 = C.buildDelivery(o, { lines: [{ sku: 'AA-1', qty: '300' }] }, 'DN-2026-0002', '2026-12-14'); d2.status = 'Delivered';
  assert.equal(C.orderStatus(o, [d1, d2], []), 'Delivered');
  d1.invoice = 'INV-2026-0001'; d2.invoice = 'INV-2026-0002';
  const live = [{ number: 'INV-2026-0001' }, { number: 'INV-2026-0002' }]; assert.equal(C.orderStatus(o, [d1, d2], live), 'Invoiced');
  live[1].void = { reason: 'x' }; assert.equal(C.orderStatus(o, [d1, d2], live), 'Delivered', 'a void invoice releases the delivery note');
});
test('delivery notes: quantities are checked against what is still to deliver, and carry no prices', () => {
  const o = C.buildOrder({ clientId: 'C1', lines: [{ sku: 'AA-1', qty: '100' }, { sku: 'BB-2', qty: '50' }] }, ctx, 'ORD-2026-0001');
  const t = r => r.map(x => x.text).join(' | ');
  assert.match(t(C.checkDelivery(o, [], { lines: [{ sku: 'AA-1', qty: '' }, { sku: 'BB-2', qty: '0' }] })), /Enter a quantity for at least one line\./);
  assert.match(t(C.checkDelivery(o, [], { lines: [{ sku: 'AA-1', qty: '101' }] })), /Enter a quantity of 100 or less for AA-1, the amount still to deliver\./);
  assert.match(t(C.checkDelivery(o, [], { lines: [{ sku: 'AA-1', qty: 'lots' }] })), /whole-number quantity for AA-1/);
  assert.equal(C.checkDelivery(o, [], { lines: [{ sku: 'AA-1', qty: '40' }] }).length, 0);
  const d = C.buildDelivery(o, { lines: [{ sku: 'AA-1', qty: '40' }, { sku: 'BB-2', qty: '' }] }, 'DN-2026-0001', '2026-12-14');
  same(d.lines, [{ sku: 'AA-1', description: 'Box', qty: 40 }]); assert.ok(!JSON.stringify(d).match(/price|pence|net|gross/i));
  assert.match(t(C.checkDelivery(o, [d], { lines: [{ sku: 'AA-1', qty: '61' }] })), /60 or less/);
  assert.match(t(C.checkMarkDelivered({ receivedBy: ' ', date: '2026-12-14' }, '2026-12-14')), /name of the person who received/);
  assert.match(t(C.checkMarkDelivered({ receivedBy: 'A', date: '2026-12-20' }, '2026-12-14')), /Enter a delivered date that is not in the future\./);
  assert.match(t(C.checkMarkDelivered({ receivedBy: 'A', date: '2026-12-05' }, '2026-12-14', '2026-12-08')), /Enter a delivered date on or after the order date\./);
  assert.match(t(C.checkMarkDelivered({ receivedBy: 'A', date: '2026-12-10' }, '2026-12-14', '2026-12-08', { '2026-12': { date: '2027-01-02' } })), /Enter a date in an open month \(December 2026 is locked\)\./);
  assert.equal(C.checkMarkDelivered({ receivedBy: 'A', date: '2026-12-10' }, '2026-12-14', '2026-12-08', {}).length, 0);
  assert.equal(C.checkMarkDelivered({ receivedBy: 'A', date: '2026-12-14' }, '2026-12-14').length, 0);
});
test('invoices are never typed: the input copies the delivery note customer and lines', () => {
  const o = C.buildOrder({ clientId: 'C1', lines: [{ sku: 'AA-1', qty: '100' }] }, ctx, 'ORD-2026-0001');
  const d = C.buildDelivery(o, { lines: [{ sku: 'AA-1', qty: '40' }] }, 'DN-2026-0001', '2026-12-14');
  const input = C.invoiceInputFromDelivery(d, '2026-12-14'); same(input, { clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '40' }] });
  const inv = C.buildInvoice(input, ctx, 'INV-2026-0001'); assert.equal(inv.lines[0].qty, 40); assert.equal(inv.lines[0].unitPence, 62);
});
test('seed chain: every number runs 1, 2, 3 with no gaps, earlier dates have lower numbers, and links agree both ways', () => {
  const { build } = require('../build/build.js'), S = build();
  [['QUO', S.quotes.filter(q => q.number).map(q => q.number)], ['ORD', S.orders.map(o => o.number)], ['DN', S.deliveries.map(d => d.number)], ['INV', S.invoices.map(i => i.number)], ['PAY', S.payments.filter(p => !/^DCN-/.test(p.id)).map(p => p.id)]].forEach(([pre, list]) => same(C.checkDocSequence(pre, list), [], pre));
  const byDate = (list, key, dk) => { const s = list.slice().sort((a, b) => a[key] < b[key] ? -1 : 1); for (let i = 1; i < s.length; i++) assert.ok(s[i - 1][dk] <= s[i][dk], key + ' ' + s[i][key]); };
  byDate(S.orders, 'number', 'date'); byDate(S.deliveries, 'number', 'date'); byDate(S.invoices, 'number', 'issueDate'); byDate(S.quotes.filter(q => q.number), 'number', 'sentAt'); byDate(S.payments.filter(p => !/^DCN-/.test(p.id)), 'id', 'date');
  S.invoices.forEach(i => { const d = S.deliveries.find(x => x.number === i.dn), o = S.orders.find(x => x.number === i.order); assert.ok(d && o, i.number); assert.equal(d.invoice, i.number); assert.equal(d.order, o.number); assert.ok(o.date <= d.date && d.date <= i.issueDate, 'dates run in order for ' + i.number); });
  S.quotes.filter(q => q.order).forEach(q => assert.equal(S.orders.find(o => o.number === q.order).quote, q.number));
  S.orders.filter(o => o.quote).forEach(o => assert.equal(S.quotes.find(q => q.number === o.quote).order, o.number));
  const st = o => C.orderStatus(o, S.deliveries, S.invoices), counts = {}; S.orders.forEach(o => { counts[st(o)] = (counts[st(o)] || 0) + 1; });
  same(counts, { Invoiced: 10, Open: 1, 'Part delivered': 1, Delivered: 1, Cancelled: 1 });
  assert.equal(Object.values(counts).reduce((a, b) => a + b, 0), S.orders.length, 'tile counts add up');
});

test('cash flow periods: one forecast by day, week or month for any From and To dates', () => {
  const items = [
    { id: 'I1', kind: 'in', label: 'INV-1', due: '2026-12-16', amountPence: 100000 },
    { id: 'I2', kind: 'in', label: 'INV-2', due: '2026-12-30', amountPence: 50000 },
    { id: 'B1', kind: 'out', label: 'Bill', due: '2026-12-18', amountPence: 30000 },
    { id: 'B2', kind: 'out', label: 'Bill 2', due: '2027-01-20', amountPence: 20000 }
  ];
  const base = { today: '2026-12-14', opening: '1000', minimum: '500', items, from: '2026-12-14', to: '2027-01-24' };
  const w = C.buildCashPeriods(Object.assign({}, base, { by: 'week' }));
  const d = C.buildCashPeriods(Object.assign({}, base, { by: 'day' }));
  const m = C.buildCashPeriods(Object.assign({}, base, { by: 'month' }));
  assert.equal(w.ok, true);
  assert.equal(d.weeks.length, 42); assert.equal(w.weeks.length, 6); assert.equal(m.weeks.length, 2);
  [w, d, m].forEach(r => { assert.equal(r.openingPence, 100000); assert.equal(r.totalReceiptsPence, 150000); assert.equal(r.totalPaymentsPence, 50000); assert.equal(r.closingPence, 200000); assert.equal(r.weeks[r.weeks.length - 1].closing, 200000); });
  const sub = C.buildCashPeriods(Object.assign({}, base, { by: 'week', from: '2026-12-21', to: '2027-01-03' }));
  assert.equal(sub.weeks.length, 2); assert.equal(sub.openingPence, 100000 + 100000 - 30000); assert.equal(sub.totalReceiptsPence, 50000);
  assert.equal(sub.closingPence, sub.openingPence + 50000);
  assert.equal(C.buildCashPeriods(Object.assign({}, base, { from: '2026-12-20', to: '2026-12-10' })).ok, false);
  assert.match(C.buildCashPeriods(Object.assign({}, base, { from: '2026-12-20', to: '2026-12-10' })).problems[0], /Enter a To date on or after the From date/);
  assert.equal(C.buildCashPeriods(Object.assign({}, base, { opening: 'abc' })).ok, false);
});

test('credit note document: Draft label, no DCN, owed line only after approval', () => {
  const inv = { client: { name: 'A', address: '', country: 'United Kingdom' } };
  const draft = C.renderCreditNoteHtml({ id: 'DCN-2026-0001', date: '2026-12-14', invoice: 'INV-2026-0001', reason: 'x', netPence: 100, vatPence: 20, amountPence: 120 }, inv);
  assert.match(draft, /Draft/); assert.doesNotMatch(draft, /DCN/);
  const done = C.renderCreditNoteHtml({ id: 'CN-2026-0001', date: '2026-12-14', invoice: 'INV-2026-0001', reason: 'x', netPence: 100, vatPence: 20, amountPence: 120 }, inv);
  assert.match(done, /CN-2026-0001/); assert.match(done, /INV-2026-0001/); assert.doesNotMatch(done, /reduces/);
  assert.match(done, /VAT rate/); assert.match(done, /Unit price excl\. VAT/); assert.match(done, /Quantity/); assert.match(done, /Reason:/); assert.match(done, /Invoice credited/);
  const two = C.creditNoteLines({ invoice: 'INV-1', netPence: 1000, vatPence: 150, amountPence: 1150 }, { vatSummary: [{ ratePct: 20, net: 500, vat: 100 }, { ratePct: 5, net: 500, vat: 25 }] });
  assert.equal(two.length, 2); assert.equal(two[0].netPence + two[1].netPence, 1000); assert.equal(two[0].vatPence + two[1].vatPence, 150);
});

test('cash flow weeks run Monday to Sunday, the first one may be short', () => {
  const base = { today: '2026-12-18', opening: 1000, items: [] };
  const r = C.buildCashPeriods(Object.assign({}, base, { by: 'week', from: '2026-12-18', to: '2027-01-10' }));
  assert.equal(JSON.stringify(r.weeks.map(w => [w.start, w.end])), JSON.stringify([['2026-12-18', '2026-12-20'], ['2026-12-21', '2026-12-27'], ['2026-12-28', '2027-01-03'], ['2027-01-04', '2027-01-10']]));
});

test('error messages start with Enter or Select, and a due date is the terms date as it falls', () => {
  const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..');
  const src = fs.readFileSync(path.join(root, 'src/Core.gs'), 'utf8') + fs.readFileSync(path.join(root, 'build/page.template.html'), 'utf8');
  assert.equal((src.replace(/'Make the requested changes'/g, '').match(/'(Type|Pick|Tick|Say|Write|Put|Choose|Fill|Copy|Make) [a-z]/g) || []).filter(m => !/Make sure/.test(m)).length, 0);
  assert.equal(C.dueDate('2026-11-25', '30 days'), '2026-12-25');
  assert.equal(C.dueDate('2026-12-18', '14 days'), '2027-01-01');
});

test('weekend and bank holiday settling: VAT, HMRC and wages move back, receipts move forward', () => {
  assert.equal(C.settleBackDate('2026-12-19', '2026-12-14'), '2026-12-18');   // Saturday
  assert.equal(C.settleBackDate('2026-12-20', '2026-12-14'), '2026-12-18');   // Sunday
  assert.equal(C.settleBackDate('2026-12-25', '2026-12-14'), '2026-12-24');   // bank holiday
  const items = [
    { id: 'V', kind: 'out', cat: 'vat', label: 'VAT', due: '2026-12-19', amountPence: 10000 },
    { id: 'W', kind: 'out', cat: 'other', label: 'Wages', due: '2026-12-20', amountPence: 20000 },
    { id: 'H', kind: 'out', cat: 'other', label: 'PAYE', hmrc: true, due: '2026-12-26', amountPence: 5000 },
    { id: 'R', kind: 'in', label: 'INV-9', due: '2026-12-19', amountPence: 30000 }
  ];
  const r = C.buildCashPeriods({ today: '2026-12-14', opening: '1000', minimum: '0', items, from: '2026-12-14', to: '2026-12-31', by: 'day', settle: true });
  assert.ok(r.ok, JSON.stringify(r.problems));
  const at = d => r.weeks.find(w => w.start === d);
  assert.equal(at('2026-12-18').payments, 10000 + 20000, 'VAT Saturday and wages Sunday paid Friday');
  assert.equal(at('2026-12-24').payments, 5000, 'HMRC item on 26 Dec paid on 24 Dec');
  assert.equal(at('2026-12-21').receipts, 30000, 'Saturday receipt arrives Monday');
  assert.equal(at('2026-12-19').payments + at('2026-12-20').payments + at('2026-12-26').payments, 0);
});

test('cash flow: From in the past is refused; day, week and month give the same alerts', () => {
  const items = [{ id: 'I1', kind: 'in', label: 'INV-1', due: '2026-12-16', amountPence: 10000 }, { id: 'B1', kind: 'out', label: 'Bill', due: '2026-12-18', amountPence: 150000 }, { id: 'I2', kind: 'in', label: 'INV-2', due: '2027-01-20', amountPence: 200000 }];
  const base = { today: '2026-12-14', opening: '1000', minimum: '500', items, from: '2026-12-14', to: '2027-03-31' };
  const past = C.buildCashPeriods(Object.assign({}, base, { from: '2026-12-01', by: 'week' }));
  assert.equal(past.ok, false); assert.equal(past.problems[0], 'Enter a From date from today.');
  const rs = ['day', 'week', 'month'].map(by => C.buildCashPeriods(Object.assign({}, base, { by })));
  rs.forEach(r => assert.ok(r.ok));
  ['daysBelow'].forEach(k => assert.equal(rs[0][k], rs[1][k]) || assert.equal(rs[0][k], rs[2][k]));
  assert.equal(rs[0].below.date, rs[1].below.date); assert.equal(rs[0].below.date, rs[2].below.date);
  assert.equal(rs[0].lowest && rs[0].lowest.closingPence, rs[2].lowest && rs[2].lowest.closingPence);
});

test('README: no banned words, and it matches the screens on the main names', () => {
  const fs = require('fs'), path = require('path');
  const txt = fs.readFileSync(path.join(__dirname, '..', 'README.md'), 'utf8');
  const banned = [/Heads up/i, /(^|[\s(])Fix:/m, /\bNote:/, /\bsimply\b/i, /\bjust\b/i, /\bseamless/i, /\bleverage/i, /\u2014/, /\bclose the month early\b/i, /Reason for locking early/i, /\bSend reminder\b/, /\bPay a week later\b/];
  banned.forEach(re => assert.ok(!re.test(txt.replace(/a scan that no message starts with "Fix:"/g, '').replace(/Simply Business/g, '')), 'README has a banned word: ' + re));
  ['Lock month', 'Create reminder draft', 'Request changes', 'Next 4 weeks', 'Next 13 weeks', 'Next 2 weeks', 'Tax point', 'Delivery date', 'Demo sign-in. Real users sign in with their own account.', 'returns, statements, purchase orders and stock are out of scope'].forEach(w => assert.ok(txt.includes(w), 'README should mention: ' + w));
});

test('reviseInvoice: new prices, a discount, delivery date and notes recalculate the totals', () => {
  const inv = C.buildInvoice({ clientId: 'C1', issueDate: '2026-12-14', lines: [{ sku: 'AA-1', qty: '10', price: '' }] }, ctx, 'DINV-1');
  const bad = C.reviseInvoice(inv, { prices: [0], discountPct: 5, supplyDate: '2026-12-10', notes: '' });
  assert.equal(bad.ok, false); assert.match(bad.problems[0], /^Enter the unit price on line 1/);
  const r = C.reviseInvoice(inv, { prices: [100], discountPct: 10, supplyDate: '2026-12-10', notes: ' Split delivery ' });
  assert.equal(r.ok, true); assert.equal(inv.lines[0].net, 900); assert.equal(inv.totals.vat, 180); assert.equal(inv.totals.gross, 1080);
  assert.equal(inv.supplyDate, '2026-12-10'); assert.equal(inv.notes, 'Split delivery');
  C.reviseInvoice(inv, { prices: [100], discountPct: 0, supplyDate: '', notes: '' });
  assert.equal(inv.lines[0].discountPct, undefined); assert.equal(inv.totals.net, 1000);
});
