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
function build() {
  const pctx = {
    products: seed.products.map(p => ({ sku: p.sku, name: p.name, pricePence: C.toPence(p.price), vatRate: p.vatRate })),
    clients: seed.parties.filter(p => p.type === 'Client').map(p => ({ id: p.id, name: p.name, email: p.email, terms: p.terms, country: p.country, address: p.address }))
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
  const payments = [];
  invoices.forEach(inv => {
    inv.seedPays.forEach(sp => {
      const amount = sp[0] === 'full' ? inv.totals.gross : C.toPence(sp[0]);
      payments.push({ id: 'P' + String(payments.length + 1).padStart(2, '0'), invoice: inv.number, date: C.addDays(inv.dueDate, sp[1]), amountPence: amount, method: 'Bank transfer' });
    });
    delete inv.seedPays;
  });
  const bills = seed.supplierSeeds.map(b => {
    const sup = seed.parties.find(p => p.name === b.supplier), due = C.addDays(seed.DEMO_TODAY, b.due), gross = C.toPence(b.amount);
    return { id: b.id, supplier: b.supplier, ref: b.ref, amountPence: gross, due, date: C.addDays(due, -C.parseTerms(sup.terms)),
      vatPence: sup.country === 'United Kingdom' ? Math.round(gross / 6) : 0, check: b.check, paid: b.paid, note: b.note };
  });
  return { demoToday: seed.DEMO_TODAY, opening: C.toPence(seed.OPENING_BALANCE), products: pctx.products.map((p, i) => Object.assign({}, p, {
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
      l.qty, num(l.unitPence), num(l.net), l.ratePct, num(l.vat), num(l.gross), inv.taxPoint || inv.issueDate]));
    regRows.push([inv.number, inv.docType, inv.issueDate, inv.dueDate, inv.client.id, inv.client.name, num(inv.totals.net), num(inv.totals.vat), num(inv.totals.gross), C.outstandingPence(inv, S.payments) <= 0 ? 'TRUE' : 'FALSE', '']);
  });
  w('sales_log.csv', [['Invoice no', 'Document type', 'Issue date', 'Due date', 'Client ID', 'Client', 'Product code', 'Description', 'Quantity', 'Unit price', 'Amount excl. VAT', 'VAT rate %', 'VAT', 'Total incl. VAT', 'Tax point']].concat(logRows));
  w('invoice_register.csv', [['Invoice no', 'Document type', 'Issue date', 'Due date', 'Client ID', 'Client', 'Total excl. VAT', 'Total VAT', 'Total incl. VAT', 'Paid', 'PDF link']].concat(regRows));
  w('payments.csv', [['Payment ID', 'Invoice no', 'Payment date', 'Amount', 'Method']].concat(S.payments.map(p => [p.id, p.invoice, p.date, num(p.amountPence), p.method])));
  w('supplier_invoices.csv', [['Supplier', 'Invoice no', 'Amount due', 'Due date', 'Check', 'Paid', 'Note', 'Invoice date', 'VAT']]
    .concat(S.bills.map(b => [b.supplier, b.ref, num(b.amountPence), b.due, b.check ? 'Check' : '', b.paid ? 'TRUE' : 'FALSE', b.note, b.date, num(b.vatPence)])));
  w('users.csv', [['Name', 'Email', 'Role', 'Status', 'Last active']].concat(seed.users.map(u => [u.name, u.email, u.role, u.status, u.lastActive])));
  w('issue_form_layout.csv', [['Cell', 'What goes there'], ['B2', 'Client name (drop-down from Clients and suppliers)'], ['B3', 'Invoice date'],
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
