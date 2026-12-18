// Dev-time helper (not needed to RUN the demo). Makes the CSV files and docs/index.html from the shared core + seed data.
// Usage: node build/build.js
const fs = require('fs'), path = require('path'), vm = require('vm');
const root = path.join(__dirname, '..');
const coreSrc = fs.readFileSync(path.join(root, 'src/Core.gs'), 'utf8');
const ctx = {}; vm.createContext(ctx); vm.runInContext(coreSrc, ctx);
const seed = require('./seed.js');
const C = ctx;

// Real photos go in assets/products/<code>.jpg or .png. Until they arrive the page shows a placeholder.
function imageFileFor(sku) {
  for (const ext of ['jpg', 'png']) if (fs.existsSync(path.join(root, 'assets', 'products', sku + '.' + ext))) return sku + '.' + ext;
  return '';
}
// Every document in the chain gets its number from its date: an earlier date always has a lower number, with no gaps.
function numberByDate(list, prefix, dateOf) {
  const sorted = list.map((x, i) => ({ x, i })).sort((a, b) => dateOf(a.x) < dateOf(b.x) ? -1 : dateOf(a.x) > dateOf(b.x) ? 1 : a.i - b.i);
  sorted.forEach((e, k) => { e.x.number = C.formatDocNumber(prefix, +dateOf(e.x).slice(0, 4), k + 1); });
}
function buildChain(invoices, pctx) {
  const prodOf = sku => pctx.products.find(p => p.sku === sku), nameOf = sku => C.productName(Object.assign({}, prodOf(sku), seed.products.find(p => p.sku === sku)));
  const clientName = id => pctx.clients.find(c => c.id === id).name;
  const mk = (sku, qty) => ({ sku, description: nameOf(sku), qty });
  const quotes = [], orders = [], dns = [];
  let qd = 0;
  // 1. Every seeded invoice came from a delivered delivery note, from an order, and every third one from an accepted quote.
  invoices.forEach((inv, i) => {
    const I = inv.issueDate, lines = inv.lines.map(l => mk(l.sku, l.qty));
    const ord = { date: C.addDays(I, -6), clientId: inv.client.id, client: { id: inv.client.id, name: inv.client.name }, quote: '', lines, cancelled: null, hist: [] };
    if (i % 3 === 0) {
      const q = { id: '', number: '', clientId: inv.client.id, date: C.addDays(I, -12), validUntil: C.addDays(I, 18), status: 'Accepted', sentAt: C.addDays(I, -12), sentBy: 'Sam Moss', decidedAt: C.addDays(I, -7), lines: lines.map(l => ({ sku: l.sku, qty: String(l.qty) })), order: '' };
      quotes.push(q); ord.q = q;
    }
    const dn = { date: C.addDays(I, -2), clientId: inv.client.id, client: ord.client, lines: lines.map(l => Object.assign({}, l)), status: 'Delivered', deliveredDate: C.addDays(I, -1), receivedBy: 'Goods in', invoice: inv.number, hist: [], o: ord };
    inv._o = ord; inv._d = dn; orders.push(ord); dns.push(dn);
  });
  // 2. Orders still moving through the chain.
  const extraQ = [
    { id: 'x1', clientId: 'C01', date: '2026-12-07', validUntil: '2027-01-06', status: 'Sent', sentAt: '2026-12-07', sentBy: 'Sam Moss', lines: [{ sku: 'BX-KRAFT-M-NAT', qty: '300' }, { sku: 'RB-SATIN-10-RED', qty: '60' }] },
    { id: 'x2', clientId: 'C03', date: '2026-11-20', validUntil: '2026-12-10', status: 'Sent', sentAt: '2026-11-20', sentBy: 'Sam Moss', lines: [{ sku: 'BX-GIFT-M-BLK', qty: '150' }] },
    { id: 'x3', clientId: 'C05', date: '2026-12-10', validUntil: '2027-01-09', status: 'Accepted', sentAt: '2026-12-10', sentBy: 'Sam Moss', decidedAt: '2026-12-12', lines: [{ sku: 'BG-PAPER-S-NAT', qty: '800' }, { sku: 'TP-TISSUE-50-WHT', qty: '100' }] },
    { id: 'x4', clientId: 'C06', date: '2026-12-14', validUntil: '2027-01-13', status: 'Draft', lines: [{ sku: 'RB-SATIN-10-RED', qty: '250' }] },
    { id: 'x5', clientId: 'C04', date: '2026-12-01', validUntil: '2026-12-31', status: 'Declined', sentAt: '2026-12-01', sentBy: 'Sam Moss', decidedAt: '2026-12-08', lines: [{ sku: 'BX-KRAFT-S-NAT', qty: '600' }] }
  ];
  extraQ.forEach(q => quotes.push(Object.assign(q, { number: '', order: '' })));
  const cl = id => ({ id, name: clientName(id) });
  const o1 = { date: '2026-12-08', clientId: 'C03', client: cl('C03'), quote: '', lines: [mk('LB-ROUND-30-GLD', 60)], cancelled: null, hist: [] };
  const d1 = { date: '2026-12-10', clientId: 'C03', client: cl('C03'), lines: [mk('LB-ROUND-30-GLD', 60)], status: 'Delivered', deliveredDate: '2026-12-11', receivedBy: 'Ruth Penhale', invoice: '', hist: [], o: o1 };
  const o2 = { date: '2026-12-09', clientId: 'C01', client: cl('C01'), quote: '', lines: [mk('BG-PAPER-M-WHT', 600)], cancelled: null, hist: [] };
  const d2 = { date: '2026-12-12', clientId: 'C01', client: cl('C01'), lines: [mk('BG-PAPER-M-WHT', 300)], status: 'Delivered', deliveredDate: '2026-12-12', receivedBy: 'Mina Harlow', invoice: '', hist: [], o: o2 };
  const d3 = { date: '2026-12-14', clientId: 'C01', client: cl('C01'), lines: [mk('BG-PAPER-M-WHT', 100)], status: 'Ready to despatch', deliveredDate: '', receivedBy: '', invoice: '', hist: [], o: o2 };
  const o3 = { date: '2026-12-12', clientId: 'C04', client: cl('C04'), quote: '', lines: [mk('TP-TISSUE-50-SAG', 120)], cancelled: null, hist: [] };
  const o4 = { date: '2026-11-30', clientId: 'C05', client: cl('C05'), quote: '', lines: [mk('BG-COTTON-M-NAT', 100)], cancelled: { date: '2026-12-02', by: 'Sam Moss', reason: 'Customer changed their mind' }, hist: [] };
  orders.push(o1, o2, o3, o4); dns.push(d1, d2, d3);
  // 3. Numbers, by date.
  const sentQ = quotes.filter(q => q.sentAt);
  numberByDate(sentQ, 'QUO', q => q.sentAt);
  quotes.forEach(q => { q.id = q.number || 'QD-' + (++qd); });
  numberByDate(orders, 'ORD', o => o.date);
  numberByDate(dns, 'DN', d => d.date);
  // 4. Links, both ways.
  orders.forEach(o => { if (o.q) { o.quote = o.q.number; o.q.order = o.number; delete o.q; } });
  dns.forEach(d => { d.order = d.o.number; delete d.o; });
  invoices.forEach(inv => { inv.order = inv._o.number; inv.dn = inv._d.number; delete inv._o; delete inv._d; });
  return { quotes, orders, deliveries: dns };
}
function build() {
  const pctx = {
    products: seed.products.map(p => ({ sku: p.sku, name: p.name, colour: p.colour, pricePence: C.toPence(p.price), vatRate: p.vatRate })),
    settings: JSON.parse(JSON.stringify(C.DEFAULT_SETTINGS)), today: seed.DEMO_TODAY,
    clients: seed.parties.filter(p => p.type === 'Customer').map(p => ({ id: p.id, name: p.name, email: p.email, terms: p.terms, country: p.country, address: p.address }))
  };
  const withIssue = seed.invoiceSeeds.map(s => {
    const cl = pctx.clients.find(c => c.id === s.client);
    const due = C.addDays(seed.DEMO_TODAY, s.due);
    return Object.assign({}, s, { issue: C.addDays(due, -C.parseTerms(cl.terms)) });
  }).sort((a, b) => a.issue < b.issue ? -1 : a.issue > b.issue ? 1 : 0);
  const invoices = withIssue.map((s, i) => {
    const inv = C.buildInvoice({ clientId: s.client, issueDate: s.issue, lines: s.lines.map(l => ({ sku: l[0], qty: l[1] * seed.QTY_SCALE, price: '' })) },
      pctx, C.formatInvoiceNumber(+s.issue.slice(0, 4), seed.FIRST_SEED_SEQ + i));
    inv.seedPays = s.pays;
    if (i < withIssue.length - 1) { inv.sentAt = inv.issueDate; inv.sentBy = 'Sam Moss'; }
    inv.approval = { status: 'Approved', by: 'Hannah Linden', date: inv.issueDate, reasons: [] };
    return inv;
  });
  const chain = buildChain(invoices, pctx);
  const payments = [];
  invoices.forEach(inv => {
    inv.seedPays.forEach(sp => {
      const amount = sp[0] === 'full' ? inv.totals.gross : C.toPence(sp[0]);
      payments.push({ id: '', invoice: inv.number, date: C.addDays(inv.dueDate, sp[1]), amountPence: amount, method: 'Bank transfer' });
    });
    delete inv.seedPays;
  });
  payments.sort((a, b) => a.date < b.date ? -1 : a.date > b.date ? 1 : 0);
  payments.forEach((p, i) => { p.id = C.formatDocNumber('PAY', +p.date.slice(0, 4), i + 1); });
  // One credit note is waiting for the owner, so the Credit notes screen opens with a document to review.
  const cnInv = invoices[invoices.length - 2], cnAmt = 5000, cnVat = cnInv.totals.gross ? Math.round(cnAmt * cnInv.totals.vat / cnInv.totals.gross) : 0;
  payments.push({ id: C.formatDocNumber('DCN', +seed.DEMO_TODAY.slice(0, 4), 1), invoice: cnInv.number, date: C.addDays(seed.DEMO_TODAY, -1), amountPence: cnAmt, netPence: cnAmt - cnVat, vatPence: cnVat, method: C.CREDIT_METHOD,
    reason: 'Damaged cartons on delivery', by: 'Sam Moss', pending: true, approval: { status: 'Waiting', by: '', date: '' } });
  const bills = seed.supplierSeeds.map(b => {
    const sup = seed.parties.find(p => p.name === b.supplier), due = C.addDays(seed.DEMO_TODAY, b.due), gross = C.toPence(b.amount);
    return { id: b.id, supplier: b.supplier, ref: b.ref, amountPence: gross, due, date: C.addDays(due, -C.parseTerms(sup.terms)),
      vatPence: sup.country === 'United Kingdom' ? Math.round(gross / 6) : 0, check: b.check, paid: b.paid, note: b.note };
  });
  return { demoToday: seed.DEMO_TODAY, opening: C.toPence(seed.OPENING_BALANCE), quotes: chain.quotes, orders: chain.orders, deliveries: chain.deliveries,
    products: pctx.products.map((p, i) => Object.assign({}, p, {
    category: seed.products[i].category, size: seed.products[i].size, colour: seed.products[i].colour,
    image: imageFileFor(seed.products[i].sku) ? 'assets/products/' + imageFileFor(seed.products[i].sku) : '' })),
    parties: seed.parties, users: seed.users, invoices, payments, bills, samples: seed.importSamples };
}

const q = v => { v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
const csv = rows => rows.map(r => r.map(q).join(',')).join('\n') + '\n';
const num = p => (p / 100).toFixed(2);

function writeCsv(S) {
  const d = path.join(root, 'src/csv'); fs.mkdirSync(d, { recursive: true });
  const w = (n, rows) => fs.writeFileSync(path.join(d, n), csv(rows));
  w('product_list.csv', [['Product code', 'Name', 'Category', 'Size', 'Colour', 'Unit price', 'VAT rate %', 'Rate note', 'Image']]
    .concat(seed.products.map(p => [p.sku, p.name, p.category, p.size, p.colour, p.price.toFixed(2), p.vatRate, 'example rate', imageFileFor(p.sku)])));
  w('clients_suppliers.csv', [['ID', 'Type', 'Name', 'Contact', 'Email', 'Payment terms', 'Country', 'Invoice folder', 'Address']]
    .concat(seed.parties.map(p => [p.id, p.type, p.name, p.contact, p.email, p.terms, p.country, p.drive, p.address])));
  const logRows = [], regRows = [];
  S.invoices.forEach(inv => {
    inv.lines.forEach(l => logRows.push([inv.number, inv.docType, inv.issueDate, inv.dueDate, inv.client.id, inv.client.name, l.sku, l.description,
      l.qty, num(l.unitPence), num(l.net), l.ratePct, num(l.vat), num(l.gross)]));
    regRows.push([inv.number, inv.docType, inv.issueDate, inv.dueDate, inv.client.id, inv.client.name, num(inv.totals.net), num(inv.totals.vat), num(inv.totals.gross), C.outstandingPence(inv, S.payments) <= 0 ? 'TRUE' : 'FALSE', '']);
  });
  w('sales_log.csv', [['Invoice no', 'Document type', 'Issue date', 'Due date', 'Customer ID', 'Customer', 'Product code', 'Description', 'Quantity', 'Unit price', 'Amount excl. VAT', 'VAT rate %', 'VAT', 'Total incl. VAT']].concat(logRows));
  w('invoice_register.csv', [['Invoice no', 'Document type', 'Issue date', 'Due date', 'Customer ID', 'Customer', 'Total excl. VAT', 'Total VAT', 'Total incl. VAT', 'Paid', 'PDF link']].concat(regRows));
  w('payments.csv', [['Payment ID', 'Invoice no', 'Payment date', 'Amount', 'Method']].concat(S.payments.map(p => [p.id, p.invoice, p.date, num(p.amountPence), p.method])));
  w('supplier_invoices.csv', [['Supplier', 'Invoice no', 'Amount due', 'Due date', 'Check', 'Paid', 'Note', 'Invoice date', 'VAT']]
    .concat(S.bills.map(b => [b.supplier, b.ref, num(b.amountPence), b.due, b.check ? 'Check' : '', b.paid ? 'TRUE' : 'FALSE', b.note, b.date, num(b.vatPence)])));
  w('users.csv', [['Name', 'Email', 'Role', 'Status', 'Last active']].concat(seed.users.map(u => [u.name, u.email, u.role, u.status, u.lastActive])));
  w('issue_form_layout.csv', [['Cell', 'What goes there'], ['B2', 'Customer name (drop-down from Customers and suppliers)'], ['B3', 'Invoice date'],
    ['E2', 'Reason for the price change (needed if any price differs from the list price)'], ['A5:C5', 'Headings: Product code, Quantity, Price (leave blank to use the list price)'], ['A6:C20', 'Up to 15 product lines']]);
  w('cash_flow_layout.csv', [['Cell', 'What goes there'], ['B1', 'Opening balance, typed by you'], ['B2', '=TODAY()'], ['B3', '13'],
    ['A5:F5', 'Date, Cash in, Cash out, Net cash flow, Closing balance, Flag'], ['A6:F18', 'One row per day, made by "Set up the Cash flow tab"'], ['A21 onwards', 'Overdue lists (formulas)']]);
}

function writePage(S) {
  const tpl = fs.readFileSync(path.join(__dirname, 'page.template.html'), 'utf8');
  const out = tpl.replace('/*CORE*/', () => coreSrc).replace('/*SEED*/', () => 'var SEED = ' + JSON.stringify(S) + ';');
  fs.writeFileSync(path.join(root, 'docs/index.html'), out);
  // GitHub Pages serves only docs/, so the page needs its own copy of the pictures and logo.
  const dd = path.join(root, 'docs', 'assets'), pd = path.join(dd, 'products');
  fs.mkdirSync(pd, { recursive: true });
  fs.copyFileSync(path.join(root, 'assets', 'internova-logo.png'), path.join(dd, 'internova-logo.png'));
  for (const f of fs.readdirSync(path.join(root, 'assets', 'products'))) if (/\.(jpe?g|png)$/i.test(f)) fs.copyFileSync(path.join(root, 'assets', 'products', f), path.join(pd, f));
}

if (require.main === module) {
  const S = build(); writeCsv(S);
  if (fs.existsSync(path.join(__dirname, 'page.template.html'))) writePage(S);
  console.log('built', S.invoices.length, 'invoices');
}
module.exports = { build };
