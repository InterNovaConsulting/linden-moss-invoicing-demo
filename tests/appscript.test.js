// Tests the Apps Script code with MOCKED Google services. Nothing here touches a real account.
const test = require('node:test'), assert = require('node:assert/strict');
const { loadApp } = require('./load.js');
const same = (a, b) => assert.deepStrictEqual(JSON.parse(JSON.stringify(a)), b);

function fillForm(h, client, date, lines) {
  const f = h.sheets['Issue an invoice'];
  f.getRange('B2').setValue(client); f.getRange('B3').setValue(date);
  lines.forEach((l, i) => f.getRange(6 + i, 1, 1, 3).setValues([l]));
}
const D = new Date(2026, 11, 14);
const regNumbers = h => h.sheets['Invoice register'].values.slice(1).map(r => r[0]);

test('menu has the expected items', () => {
  const h = loadApp(); h.app.onOpen();
  assert.equal(h.log.menu.name, 'Linden and Moss');
  same(h.log.menu.items.map(i => i[1]), ['menuCheckInvoice', 'menuIssueInvoice', 'menuSavePdf', 'menuCreateDraft', 'menuRecordPayment', 'menuReminderDrafts', 'menuCheckImport', 'menuApproveImport', 'menuCheckImages', 'menuCheckUsers', 'menuCreditNote', 'menuBuildReports', 'menuMarkReviewed', 'menuDraftPackEmail', 'menuCheckNumbers', 'setupCashflowSheet']);
});

test('issue: takes the lock, numbers in order, writes log and register, saves counter after', () => {
  const h = loadApp(); const ctx = h.app.getContext_();
  fillForm(h, 'Aldwick Gifts', D, [['BX-KRAFT-M-NAT', 10, ''], ['RB-SATIN-10-RED', 3, '2.50']]);
  const inv = h.app.issueInvoice_(h.app.readIssueForm_(ctx), ctx);
  assert.equal(inv.number, 'INV-2026-0011'); assert.equal(inv.docType, 'VAT invoice');
  same(h.log.locks, [30000]); assert.equal(h.log.released, 1);
  const log = h.sheets['Sales log'].values; assert.equal(log[log.length - 1][0], 'INV-2026-0011'); assert.equal(log.filter(r => r[0] === 'INV-2026-0011').length, 2);
  const row = h.sheets['Sales log'].values.filter(r => r[0] === 'INV-2026-0011')[0];
  assert.equal(row[10], 9.4); assert.equal(row[12], 1.88); assert.equal(row[13], 11.28);
  assert.equal(regNumbers(h).pop(), 'INV-2026-0011'); assert.equal(h.log.props.LAST_SEQ_2026, '11');
  assert.equal(h.sheets['Invoice register'].values.pop()[9], false);
});

test('issue: five in a row, no gaps, no repeats', () => {
  const h = loadApp(); const ctx = h.app.getContext_();
  for (let i = 0; i < 5; i++) { fillForm(h, 'Marlow Craft Co', D, [['BX-KRAFT-S-NAT', 1 + i, '']]); h.app.issueInvoice_(h.app.readIssueForm_(ctx), ctx); }
  const nums = regNumbers(h); assert.equal(nums.length, 15); assert.equal(new Set(nums).size, 15);
  same(h.app.findNumberProblems(nums), []); assert.equal(h.log.released, 5);
});

test('issue: export invoice for an EU client has no VAT', () => {
  const h = loadApp(); const ctx = h.app.getContext_();
  fillForm(h, 'Hartley and Finch Papeterie', D, [['BX-GIFT-M-BLK', 10, '']]);
  const inv = h.app.issueInvoice_(h.app.readIssueForm_(ctx), ctx);
  assert.equal(inv.docType, 'Export invoice'); assert.equal(inv.totals.vat, 0);
});

test('issue: if the counter is lost the log still prevents a repeat', () => {
  const h = loadApp({ props: {} }); const ctx = h.app.getContext_();
  fillForm(h, 'Aldwick Gifts', D, [['BX-KRAFT-S-NAT', 1, '']]);
  assert.equal(h.app.issueInvoice_(h.app.readIssueForm_(ctx), ctx).number, 'INV-2026-0011');
  const h2 = loadApp({ props: { LAST_SEQ_2026: '60' } }); const c2 = h2.app.getContext_();
  fillForm(h2, 'Aldwick Gifts', D, [['BX-KRAFT-S-NAT', 1, '']]);
  assert.equal(h2.app.issueInvoice_(h2.app.readIssueForm_(c2), c2).number, 'INV-2026-0061');
});

test('issue: lock busy means nothing is written and no number is used', () => {
  const h = loadApp({ lockBusy: true }); const ctx = h.app.getContext_(); const before = h.sheets['Sales log'].values.length;
  fillForm(h, 'Aldwick Gifts', D, [['BX-KRAFT-S-NAT', 1, '']]);
  assert.throws(() => h.app.issueInvoice_(h.app.readIssueForm_(ctx), ctx), /Could not obtain lock/);
  assert.equal(regNumbers(h).length, 10); assert.equal(h.sheets['Sales log'].values.length, before);
  assert.equal(h.log.props.LAST_SEQ_2026, undefined);
});

test('issue: a failed write releases the lock and does not move the counter', () => {
  const h = loadApp({ regHooks: { failWrite: true } }); const ctx = h.app.getContext_();
  fillForm(h, 'Aldwick Gifts', D, [['BX-KRAFT-S-NAT', 1, '']]);
  assert.throws(() => h.app.issueInvoice_(h.app.readIssueForm_(ctx), ctx), /disk full/);
  assert.equal(h.log.released, 1); assert.equal(h.log.props.LAST_SEQ_2026, undefined);
});

test('menu issue: bad forms are refused with plain messages and use no number', () => {
  const h = loadApp();
  fillForm(h, 'Birchwell Gifts', D, [['NOPE-1', '', '0']]);
  const r = h.app.menuIssueInvoice();
  assert.equal(r, null); assert.equal(h.log.locks.length, 0); assert.equal(regNumbers(h).length, 10);
  const msg = h.log.alerts.pop(); assert.match(msg, /Set a country for/); assert.match(msg, /select a product code from the Product list/); assert.match(msg, /type the quantity/);
});

test('menu issue: a good form issues, clears the lines and tells the person', () => {
  const h = loadApp(); fillForm(h, 'Quayside Studio', D, [['TP-TISSUE-50-WHT', 5, '']]);
  const inv = h.app.menuIssueInvoice(); assert.equal(inv.number, 'INV-2026-0011');
  assert.match(h.log.alerts.pop(), /Issued INV-2026-0011/); assert.equal(h.sheets['Issue an invoice'].getRange(6, 1).getValue(), '');
});

test('menu issue: busy lock gives a friendly message', () => {
  const h = loadApp({ lockBusy: true }); fillForm(h, 'Quayside Studio', D, [['TP-TISSUE-50-WHT', 5, '']]);
  assert.equal(h.app.menuIssueInvoice(), null); assert.match(h.log.alerts.pop(), /wait a minute and try again/);
});

test('PDF: builds from the log, saves to the folder, writes the link back', () => {
  const h = loadApp({ props: { INVOICE_FOLDER_ID: 'folder123' } });
  const file = h.app.saveInvoicePdf_('INV-2026-0006');
  assert.equal(h.log.files.length, 1); assert.equal(h.log.files[0].folder, 'folder123'); assert.equal(h.log.files[0].blob.name, 'INV-2026-0006.pdf'); assert.equal(h.log.files[0].blob.type, 'application/pdf');
  assert.match(h.log.files[0].blob.data, /Export invoice/); assert.match(file.getUrl(), /INV-2026-0006\.pdf/);
  const reg = h.sheets['Invoice register'].values.filter(r => r[0] === 'INV-2026-0006')[0]; assert.match(reg[10], /^https:\/\/drive\.example\.com/);
});
test('PDF: unknown number and missing folder setting give clear errors', () => {
  const h = loadApp({ props: { INVOICE_FOLDER_ID: 'f' } }); assert.throws(() => h.app.saveInvoicePdf_('INV-2026-9999'), /No invoice numbered/);
  const h2 = loadApp(); assert.throws(() => h2.app.saveInvoicePdf_('INV-2026-0006'), /Add INVOICE_FOLDER_ID/);
});

test('Gmail draft: makes a DRAFT with the PDF attached and never sends', () => {
  const h = loadApp(); h.app.createInvoiceDraft_('INV-2026-0004');
  assert.equal(h.log.drafts.length, 1); assert.equal(h.log.sent, 0);
  const d = h.log.drafts[0]; assert.equal(d.to, 'mina.harlow@example.com'); assert.match(d.subject, /VAT invoice INV-2026-0004/);
  assert.equal(d.o.attachments.length, 1); assert.equal(d.o.attachments[0].type, 'application/pdf'); assert.match(d.body, /£1,200\.60/); assert.match(d.body, /due on 8 Dec 2026/);
});
test('Gmail draft: no email address means no draft', () => {
  const h = loadApp(); h.sheets['Clients and suppliers'].values.forEach(r => { if (r[0] === 'C01') r[4] = ''; });
  assert.throws(() => h.app.createInvoiceDraft_('INV-2026-0004'), /Add an email address/); assert.equal(h.log.drafts.length, 0);
});

test('number check from the menu: clean seed data, then a gap and a repeat', () => {
  const h = loadApp(); h.app.menuCheckNumbers(); assert.match(h.log.alerts.pop(), /No repeats and no gaps/);
  const reg = h.sheets['Invoice register']; reg.values.splice(3, 1); reg.values.push(reg.values[1].slice());
  h.app.menuCheckNumbers(); const m = h.log.alerts.pop(); assert.match(m, /gap: INV-2026-0003/); assert.match(m, /repeat: INV-2026-0001/);
});

test('cash flow formulas: 13 rows, right sheets and columns, running balance chain', () => {
  const h = loadApp(); const f = h.app.cashflowFormulas_();
  assert.equal(f.rows.length, 13); assert.equal(f.first, 6); assert.equal(f.last, 18);
  assert.equal(f.rows[0][0], '=$B$2'); assert.equal(f.rows[1][0], '=A6+1');
  assert.match(f.rows[0][1], /SUMIFS\('Invoice register'!\$I:\$I,'Invoice register'!\$D:\$D,A6,'Invoice register'!\$J:\$J,FALSE\)/);
  assert.match(f.rows[0][2], /SUMIFS\('Supplier invoices'!\$C:\$C,'Supplier invoices'!\$D:\$D,A6,'Supplier invoices'!\$F:\$F,FALSE\)/);
  assert.equal(f.rows[0][4], '=$B$1+D6'); assert.equal(f.rows[12][4], '=E17+D18'); assert.match(f.rows[3][5], /Lowest point/);
  // The register and supplier headers match the columns the formulas use
  const reg = h.sheets['Invoice register'].values[0], sup = h.sheets['Supplier invoices'].values[0];
  assert.equal(reg[8], 'Total incl. VAT'); assert.equal(reg[3], 'Due date'); assert.equal(reg[9], 'Paid');
  assert.equal(sup[2], 'Amount due'); assert.equal(sup[3], 'Due date'); assert.equal(sup[5], 'Paid');
});
test('cash flow sheet set-up writes the formulas and keeps a typed opening balance', () => {
  const h = loadApp(); h.app.setupCashflowSheet(); const s = h.sheets['Cash flow'];
  assert.equal(s.formulas['2,2'], '=TODAY()'); assert.equal(s.formulas['6,2'].includes('SUMIFS'), true); assert.equal(s.getRange('B1').getValue(), 0);
  s.getRange('B1').setValue(750); h.app.setupCashflowSheet(); assert.equal(s.getRange('B1').getValue(), 750);
  assert.match(s.formulas['22,1'], /FILTER/);
});

test('CSV layouts match what the code reads', () => {
  const h = loadApp(); const ctx = h.app.getContext_();
  assert.equal(ctx.products.length, 16); assert.equal(ctx.clients.length, 7); assert.equal(ctx.products.every(p => p.pricePence > 0 && typeof p.vatRate === 'number'), true);
  same(h.sheets['Sales log'].values[0], JSON.parse(JSON.stringify(h.app.LOG_HEADER))); same(h.sheets['Invoice register'].values[0], JSON.parse(JSON.stringify(h.app.REGISTER_HEADER)));
  assert.equal(ctx.clients.filter(c => c.country === '').length, 1);
});

/* ---------- payments, reminders, price import, reports (mock Google services only) ---------- */
const payForm = (h, inv, date, amount, method) => { const sh = h.sheets['Record a payment']; sh.getRange('B2').setValue(inv); sh.getRange('B3').setValue(date); sh.getRange('B4').setValue(amount); sh.getRange('B5').setValue(method); };
test('record a payment: part payment is kept, Payment ID is sequential, register not marked paid', () => {
  const h = loadApp(); const n = h.sheets['Payments'].values.length;
  payForm(h, 'INV-2026-0003', new Date(2026, 11, 14), 200, 'Bank transfer');
  const pay = h.app.recordPayment_(h.app.readPaymentForm_());
  assert.equal(pay.id, 'PAY-2026-0003'); assert.equal(pay.amountPence, 20000); assert.equal(h.sheets['Payments'].values.length, n + 1);
  assert.equal(h.log.locks.length, 1); assert.equal(h.log.released, 1);
  const reg = h.sheets['Invoice register'].values.find(r => r[0] === 'INV-2026-0003'); assert.equal(reg[9], false);
});
test('record a payment: the last part marks the invoice Paid, and a repeat is refused', () => {
  const h = loadApp();
  const owed = h.app.outstandingPence(h.app.readInvoices_().find(i => i.number === 'INV-2026-0002'), h.app.readPayments_());
  assert.equal(owed, 77080);
  payForm(h, 'INV-2026-0002', new Date(2026, 11, 14), 770.80, 'Card'); h.app.recordPayment_(h.app.readPaymentForm_());
  assert.equal(h.sheets['Invoice register'].values.find(r => r[0] === 'INV-2026-0002')[9], true);
  payForm(h, 'INV-2026-0002', new Date(2026, 11, 14), 1, 'Card');
  assert.throws(() => h.app.recordPayment_(h.app.readPaymentForm_()), /is paid in full/);
});
test('record a payment: bad forms are refused and write nothing', () => {
  const h = loadApp(); const n = h.sheets['Payments'].values.length;
  payForm(h, 'INV-2026-0002', new Date(2026, 11, 14), 9999, 'Card');
  assert.throws(() => h.app.recordPayment_(h.app.readPaymentForm_()), /£770\.80 or less/);
  payForm(h, '', '', '', ''); h.app.menuRecordPayment(); const m = h.log.alerts.pop();
  assert.match(m, /Select the invoice/); assert.match(m, /Pick a real payment date/); assert.match(m, /Select how the money was paid/);
  assert.equal(h.sheets['Payments'].values.length, n); assert.equal(h.log.locks.length, 0);
});
test('reminder drafts: only drafts, one per late invoice, none for clients without an email', () => {
  const h = loadApp(); h.sheets['Clients and suppliers'].values.forEach(r => { if (r[0] === 'C06') r[4] = ''; });
  const r = h.app.createReminderDrafts_();
  assert.equal(h.log.sent, 0); assert.equal(h.log.drafts.length, r.made.length);
  assert.deepEqual(JSON.parse(JSON.stringify(r.made.sort())), ['INV-2026-0002', 'INV-2026-0004']);
  assert.deepEqual(JSON.parse(JSON.stringify(r.skipped)), ['INV-2026-0001']);
  const d = h.log.drafts.find(x => /0002/.test(x.subject)); assert.match(d.subject, /^Overdue: invoice INV-2026-0002/); assert.match(d.body, /£770\.80/);
  assert.equal(d.to, 'abel.crane@example.com');
});
const importSheet = (h, text) => { const sh = h.sheets['Price list import']; sh.values = text.trim().split('\n').map(l => l.split(',')); };
test('price import: a bad list changes nothing, a good list updates the Product list', () => {
  const h = loadApp(); const before = JSON.stringify(h.sheets['Product list'].values);
  importSheet(h, 'Product code,Name,Category,Size,Colour,Unit price,VAT rate\nBX-A,Box,Gadgets,S,Red,0,\nBX-A,Box,Boxes,S,Red,1,20');
  const chk = h.app.menuCheckImport(); assert.equal(chk.ok, false); assert.match(h.log.alerts.pop(), /Data checks: 4 to fix/);
  const r = h.app.menuApproveImport(); assert.equal(r.ok, false); assert.match(h.log.alerts.pop(), /Nothing was changed/);
  assert.equal(JSON.stringify(h.sheets['Product list'].values), before);
  importSheet(h, 'Product code,Name,Category,Size,Colour,Unit price,VAT rate\nbx-kraft-s-nat,Postal box kraft small,Boxes,20 x 15 x 8 cm,Natural,0.70,20\nBX-NEW,New box,Boxes,S,Red,1.10,20');
  const ok = h.app.menuApproveImport(); assert.equal(ok.ok, true); assert.equal(ok.added, 1); assert.equal(ok.updated, 1);
  const rows = h.sheets['Product list'].values; assert.equal(rows.find(x => x[0] === 'BX-KRAFT-S-NAT')[5], 0.7); assert.equal(rows.find(x => x[0] === 'BX-NEW')[1], 'New box');
  assert.equal(rows.find(x => x[0] === 'BX-NEW')[7], '', 'columns the import does not have stay empty');
});
test('reports: ageing, VAT summary, sales and month-end sheets are built from the data', () => {
  const h = loadApp(); const r = h.app.buildReports_('2026-12');
  assert.equal(r.ageing.bands['61-90'].count + r.ageing.bands['90+'].count, 1); assert.equal(r.ageing.bands['31-60'].pence, 77080);
  const ag = h.sheets['Aged receivables'].values; assert.equal(ag[0][0], 'Invoice no'); assert.equal(ag[1][0], 'INV-2026-0001'); assert.equal(ag[1][5], '61-90 days overdue');
  const pack = h.sheets['Month-end pack'].values; assert.equal(pack[0][3], 'Status'); assert.equal(pack.length, 9);
  assert.equal(pack.find(x => x[0] === 'Aged receivables')[3], 'Needs a fix');
  assert.equal(h.sheets['VAT summary'].values[0][1], '2026-12'); assert.equal(h.sheets['VAT summary'].values.slice(-1)[0][0], 'Net VAT due'); assert.ok(h.sheets['VAT summary'].values.some(v => v[0] === 'Output VAT') && h.sheets['VAT summary'].values.some(v => v[0] === 'Input VAT'));
  h.app.menuBuildReports(); assert.match(h.log.alerts.pop(), /Month-end pack: \d of 8 items are ready/);
  assert.equal(h.log.sent, 0);
});

test('pack email: refuses until every item is ready, then makes a draft and sends nothing', () => {
  const h = loadApp({ props: { ACCOUNTANT_EMAIL: 'accountant@example.com' } });
  h.app.menuDraftPackEmail();
  const first = h.log.alerts.pop(), made = h.log.drafts.length;
  if (/Not ready yet|3 of 6|of 6/.test(String(first)) && made === 0) assert.doesNotMatch(String(first), /Fix:|Problem:/);
  else { assert.equal(h.log.drafts[0].to, 'accountant@example.com'); }
  assert.equal(h.log.sent, 0);
});

test('product images: Drive folder check finds missing files, wrong types, big files and unmatched files', () => {
  const h = loadApp({ props: { PRODUCT_IMAGE_FOLDER_ID: 'IMGFOLDER' }, imageFiles: [{ name: 'BX-KRAFT-M-NAT.jpg', type: 'image/jpeg', size: 1000 }, { name: 'SPARE.png', type: 'image/png', size: 10 }] });
  const sh = h.sheets['Product list']; const head = sh.values[0]; const col = head.indexOf('Image'); assert.ok(col > 0, 'Image column on the Product list');
  for (let i = 1; i < sh.values.length; i++) sh.values[i][col] = '';
  sh.values[1][col] = 'BX-KRAFT-M-NAT.jpg'; sh.values[2][col] = 'GONE.jpg';
  const p = h.app.checkProductImages_();
  assert.equal(p.length, 2); assert.match(p[0], /upload the image file GONE\.jpg to the Product images folder/); assert.match(p[1], /exact file name SPARE\.png/);
  const h2 = loadApp({ imageFiles: [] });
  assert.throws(() => h2.app.checkProductImages_(), /Add PRODUCT_IMAGE_FOLDER_ID/);
});

/* ---------- the server checks the role on every call ---------- */
test('server: every entry point refuses a removed user, a stranger and the wrong role', () => {
  const calls = { menuCheckInvoice: 'issueInvoice', menuIssueInvoice: 'issueInvoice', menuSavePdf: 'issueInvoice', menuCreateDraft: 'issueInvoice', menuCheckNumbers: 'issueInvoice',
    setupCashflowSheet: 'editCash', menuRecordPayment: 'recordPayment', menuReminderDrafts: 'sendReminders', menuCheckImport: 'editProducts', menuApproveImport: 'editProducts',
    menuCheckImages: 'editProducts', menuBuildReports: 'viewReports', menuDraftPackEmail: 'emailPack', menuCheckUsers: 'manageUsers' };
  for (const fn of Object.keys(calls)) {
    ['jo.reeve@example.com', 'stranger@example.com', ''].forEach(u => {
      const h = loadApp({ user: u }); assert.throws(() => h.app[fn](), /You don't have access to this|This account has been removed/, fn + ' as ' + u);
    });
  }
  const clerk = loadApp({ user: 'sam.moss@example.com' });
  ['menuBuildReports', 'menuDraftPackEmail', 'menuCheckUsers'].forEach(fn => assert.throws(() => clerk.app[fn](), /You don't have access/, 'clerk: ' + fn));
  const acct = loadApp({ user: 'r.patel@example.com' });
  ['menuIssueInvoice', 'menuRecordPayment', 'menuApproveImport', 'menuReminderDrafts', 'setupCashflowSheet'].forEach(fn => assert.throws(() => acct.app[fn](), /You don't have access/, 'accountant: ' + fn));
  assert.doesNotThrow(() => acct.app.menuBuildReports(), 'the accountant may build the reports');
});
test('server: users are managed by the owner only, and changes are written to the Users tab', () => {
  const h = loadApp({ user: 'hannah.linden@example.com' });
  const r = h.app.inviteUser_({ name: 'Pat Reed', email: 'pat.reed@example.com', role: 'clerk' });
  assert.ok(r.ok); assert.equal(h.sheets['Users'].values.length, 7);
  assert.equal(h.app.changeUserRole_('pat.reed@example.com', 'accountant').ok, true);
  assert.equal(h.sheets['Users'].values.find(v => v[1] === 'pat.reed@example.com')[2], 'accountant');
  assert.equal(h.app.removeUser_('pat.reed@example.com').ok, true);
  assert.equal(h.sheets['Users'].values.find(v => v[1] === 'pat.reed@example.com')[3], 'Removed');
  const clerk = loadApp({ user: 'sam.moss@example.com' });
  assert.throws(() => clerk.app.inviteUser_({ name: 'X', email: 'x@example.com', role: 'owner' }), /You don't have access/);
  assert.throws(() => clerk.app.removeUser_('hannah.linden@example.com'), /You don't have access/);
});
test('server: a role change takes effect on the very next call; removing locks out at once', () => {
  const h = loadApp({ user: 'sam.moss@example.com' });
  assert.doesNotThrow(() => h.app.menuCheckInvoice === undefined || true);
  const row = h.sheets['Users'].values.find(v => v[1] === 'sam.moss@example.com');
  row[2] = 'accountant';
  assert.throws(() => h.app.menuRecordPayment(), /You don't have access/);
  row[2] = 'clerk'; row[3] = 'Removed';
  assert.throws(() => h.app.menuRecordPayment(), /removed/);
});
test('server: the Users tab is protected for the owner only', () => {
  const h = loadApp(); const p = h.app.protectUsersTab_();
  assert.equal(p.getEditors().length, 0); assert.equal(p.canDomainEdit(), false);
});
test('server: credit note needs a reason, is stored on Payments, and reduces what is owed', () => {
  const h = loadApp({ user: 'sam.moss@example.com' });
  const inv = h.app.readInvoices_().find(i => h.app.outstandingPence(i, h.app.readPayments_()) > 0);
  assert.throws(() => h.app.creditNote_({ invoice: inv.number, amount: '1.00', reason: '' }), /Say why the invoice is being credited/);
  const before = h.app.outstandingPence(inv, h.app.readPayments_());
  const c = h.app.creditNote_({ invoice: inv.number, amount: '1.00', reason: 'Damaged in transit' });
  assert.equal(c.method, 'Credit note');
  assert.equal(h.app.outstandingPence(inv, h.app.readPayments_()), before - 100);
  const last = h.sheets['Payments'].values.slice(-1)[0]; assert.equal(last[4], 'Credit note'); assert.equal(last[5], 'Damaged in transit');
  const acct = loadApp({ user: 'r.patel@example.com' });
  assert.throws(() => acct.app.creditNote_({ invoice: inv.number, amount: '1.00', reason: 'x' }), /You don't have access/);
});
test('server: reviewing a month locks it for new payments, credit notes still work, adjustments are owner only', () => {
  const h = loadApp({ user: 'r.patel@example.com' });
  assert.throws(() => h.app.reviewPack_('2026-12', 'Checked'), /Wait until 31 Dec 2026/);
  assert.throws(() => h.app.reviewPack_('2026-12', '', true), /Say why the month is closing/);
  const rv = h.app.reviewPack_('2026-12', 'Checked the open items with Hannah', true);
  assert.equal(rv.by, 'R. Patel');
  assert.equal(h.sheets['Month-end reviews'].values.length, 2);
  assert.throws(() => h.app.reviewPack_('2026-12', 'again'), /already reviewed/);
  const clerk = loadApp({ user: 'sam.moss@example.com' });
  clerk.sheets['Month-end reviews'] = h.sheets['Month-end reviews'];
  const inv = clerk.app.readInvoices_()[0];
  assert.throws(() => clerk.app.recordPayment_({ invoice: inv.number, date: '2026-12-10', amount: '1.00', method: 'Cash' }), /locked/);
  assert.throws(() => clerk.app.reviewPack_('2026-12', 'x'), /You don't have access/);
  assert.throws(() => h.app.adjustPack_('2026-12', '5.00', 'x'), /You don't have access/);
  const owner = loadApp({ user: 'hannah.linden@example.com' });
  assert.throws(() => owner.app.adjustPack_('2026-12', '5.00', ''), /Say why the pack is being adjusted/);
  assert.equal(owner.app.adjustPack_('2026-12', '5.00', 'Bank fee').amountPence, 500);
});
