/**
 * Linden and Moss Supplies (demo build with made-up data)
 * Code.gs: the parts that talk to Google: menu, sheets, lock, Drive, Gmail.
 * Needs Core.gs in the same project. Set the Script Properties listed in the README before first use.
 * The Gmail draft step has only been tested with a mock. It has never been run against a real mailbox.
 */

var SHEET = {
  products: 'Product list',
  parties: 'Clients and suppliers',
  issue: 'Issue an invoice',
  log: 'Sales log',
  register: 'Invoice register',
  supplier: 'Supplier invoices',
  cash: 'Cash flow',
  payments: 'Payments',
  payForm: 'Record a payment',
  importSheet: 'Price list import',
  ageing: 'Aged receivables',
  vat: 'VAT summary',
  sales: 'Sales by client',
  pack: 'Month-end pack',
  users: 'Users',
  reviews: 'Month-end reviews',
  adjustments: 'Adjustments'
};
var PAYMENTS_HEADER = ['Payment ID', 'Invoice no', 'Payment date', 'Amount', 'Method', 'Reason'];
var REVIEWS_HEADER = ['Month', 'Reviewed by', 'Date', 'Note', 'Closed early', 'Snapshot'];
var ADJUSTMENTS_HEADER = ['Month', 'Amount', 'Reason', 'By', 'Date'];
// "Record a payment" sheet: B2 Invoice no, B3 Payment date, B4 Amount, B5 Method (drop-down)
var PAYFORM = { invoiceCell: 'B2', dateCell: 'B3', amountCell: 'B4', methodCell: 'B5' };

var LOG_HEADER = ['Invoice no', 'Document type', 'Issue date', 'Due date', 'Client ID', 'Client', 'Product code', 'Description',
  'Quantity', 'Unit price', 'Amount excl. VAT', 'VAT rate %', 'VAT', 'Total incl. VAT', 'Tax point'];
var REGISTER_HEADER = ['Invoice no', 'Document type', 'Issue date', 'Due date', 'Client ID', 'Client', 'Total excl. VAT', 'Total VAT', 'Total incl. VAT', 'Paid', 'PDF link'];

// Issue form layout on the "Issue an invoice" sheet
var FORM = { clientCell: 'B2', dateCell: 'B3', taxPointCell: 'B4', priceReasonCell: 'E2', firstLineRow: 6, lineCount: 15 }; // columns A=Product code, B=Quantity, C=Unit price (blank = list price)

/* ---------- Who is allowed ----------
 * Roles live in a protected "Users" tab (Name, Email, Role, Status, Last active). Staff sign in with their
 * own Google accounts. Session.getActiveUser().getEmail() gives the email of the person using the sheet
 * (when the sheet is shared with them, or the web app runs as the user accessing it).
 * Every entry point below starts with requireRole_(): the page is never trusted on its own.
 */
function currentEmail_() {
  var e = Session.getActiveUser().getEmail();
  if (!e) throw new Error(NO_ACCESS);
  return e;
}
function readUsers_() {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.users);
  if (!sh) throw new Error('The Users tab is missing. Fix: make a tab called Users with Name, Email, Role, Status, Last active.');
  return readTable_(sh).map(function (r) {
    return { name: String(r['Name']), email: String(r['Email']), role: String(r['Role']), status: String(r['Status']), lastActive: r['Last active'] instanceof Date ? cellDateIso_(r['Last active']) : String(r['Last active'] || '') };
  });
}
function writeUsers_(users) {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.users);
  var rows = users.map(function (u) { return [u.name, u.email, u.role, u.status, u.lastActive]; });
  sh.clear();
  sh.getRange(1, 1, rows.length + 1, 5).setValues([['Name', 'Email', 'Role', 'Status', 'Last active']].concat(rows));
}
/** Throws the plain no-access message unless the signed-in person may do this. what = action name or { tab: 'pack' }. */
function requireRole_(what) {
  var a = authorise(readUsers_(), currentEmail_(), what);
  if (!a.ok) throw new Error(a.message);
  return a.user;
}
/** Only the owner (who owns the file) may edit the Users tab. Uses Sheet.protect(), Protection.removeEditors() and Protection.setDomainEdit(). */
function protectUsersTab_() {
  var p = SpreadsheetApp.getActive().getSheetByName(SHEET.users).protect().setDescription('Roles: Owner only');
  p.removeEditors(p.getEditors());
  if (p.canDomainEdit()) p.setDomainEdit(false);
  return p;
}
function inviteUser_(input) {
  requireRole_('manageUsers');
  var r = inviteUser(readUsers_(), input, todayIso_());
  if (r.ok) writeUsers_(r.users);
  return r;
}
function changeUserRole_(email, role) {
  requireRole_('manageUsers');
  var r = changeRole(readUsers_(), email, role);
  if (r.ok) writeUsers_(r.users);
  return r;
}
function removeUser_(email) {
  requireRole_('manageUsers');
  var r = removeUser(readUsers_(), email);
  if (r.ok) writeUsers_(r.users);
  return r;
}
function menuCheckUsers() {
  requireRole_('manageUsers');
  var users = readUsers_(), ui = SpreadsheetApp.getUi(), problems = [], seen = {};
  users.forEach(function (u, i) {
    var key = u.email.toLowerCase();
    if (seen[key]) problems.push('Row ' + (i + 2) + ': ' + u.email + ' appears twice. Fix: keep one row for each person.');
    seen[key] = true;
    if (!rolesOf(u).length || rolesOf(u).length !== String(u.role).split(',').filter(function (x) { return x.trim(); }).length) problems.push('Row ' + (i + 2) + ': the role "' + u.role + '" is not one we use. Fix: use owner, clerk or accountant. For more than one, separate them with a comma.');
  });
  if (!ownersLeft(users, '')) problems.push('There is no active Owner. Fix: make one person an Owner.');
  ui.alert(problems.length ? 'Users need attention' : 'Users look right', problems.length ? problems.join('\n') : users.length + ' people. Roles and statuses are valid.', ui.ButtonSet.OK);
  return problems;
}

/* ---------- Menu ---------- */

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('Linden and Moss')
    .addItem('Check this invoice', 'menuCheckInvoice')
    .addItem('Issue this invoice', 'menuIssueInvoice')
    .addSeparator()
    .addItem('Save PDF of an invoice', 'menuSavePdf')
    .addItem('Create Gmail draft for an invoice', 'menuCreateDraft')
    .addSeparator()
    .addItem('Record this payment', 'menuRecordPayment')
    .addItem('Make reminder drafts for overdue invoices', 'menuReminderDrafts')
    .addSeparator()
    .addItem('Check the price list import', 'menuCheckImport')
    .addItem('Approve the price list import', 'menuApproveImport')
    .addItem('Check the product images', 'menuCheckImages')
    .addSeparator()
    .addItem('Check the Users tab', 'menuCheckUsers')
    .addItem('Make a credit note', 'menuCreditNote')
    .addItem('Build the reports', 'menuBuildReports')
    .addItem('Mark the month-end pack as reviewed', 'menuMarkReviewed')
    .addItem('Draft the email to my accountant', 'menuDraftPackEmail')
    .addItem('Check invoice numbers', 'menuCheckNumbers')
    .addItem('Set up the Cash flow tab', 'setupCashflowSheet')
    .addToUi();
}

/* ---------- Reading the sheets ---------- */

function readTable_(sheet) {
  var values = sheet.getDataRange().getValues();
  if (values.length < 2) return [];
  var head = values[0];
  return values.slice(1).filter(function (r) { return r.join('') !== ''; }).map(function (r) {
    var o = {};
    head.forEach(function (h, i) { o[h] = r[i]; });
    return o;
  });
}

function todayIso_() {
  return Utilities.formatDate(new Date(), SpreadsheetApp.getActive().getSpreadsheetTimeZone(), 'yyyy-MM-dd');
}

function cellDateIso_(v) {
  if (v instanceof Date) return Utilities.formatDate(v, SpreadsheetApp.getActive().getSpreadsheetTimeZone(), 'yyyy-MM-dd');
  return normaliseDate(v);
}

function isoToSheetDate_(iso) {
  var p = iso.split('-');
  return new Date(+p[0], +p[1] - 1, +p[2]);
}

function getContext_() {
  var ss = SpreadsheetApp.getActive();
  var products = readTable_(ss.getSheetByName(SHEET.products)).map(function (r) {
    return { sku: String(r['Product code']), name: r['Name'], pricePence: toPence(r['Unit price']) || 0, vatRate: typeof r['VAT rate %'] === 'number' ? r['VAT rate %'] : NaN };
  });
  var clients = readTable_(ss.getSheetByName(SHEET.parties)).filter(function (r) { return r['Type'] === 'Client'; }).map(function (r) {
    return { id: String(r['ID']), name: r['Name'], email: r['Email'], terms: r['Payment terms'], country: r['Country'], address: r['Address'] ? String(r['Address']) : '' };
  });
  return { products: products, clients: clients, today: todayIso_() };
}

function readIssueForm_(ctx) {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.issue);
  var clientName = String(sh.getRange(FORM.clientCell).getValue()).trim();
  var client = findByKey(ctx.clients, 'name', clientName);
  var rows = sh.getRange(FORM.firstLineRow, 1, FORM.lineCount, 3).getValues();
  return {
    clientId: client ? client.id : (clientName ? clientName : ''),
    issueDate: cellDateIso_(sh.getRange(FORM.dateCell).getValue()) || '',
    taxPoint: cellDateIso_(sh.getRange(FORM.taxPointCell).getValue()) || '',
    priceReason: String(sh.getRange(FORM.priceReasonCell).getValue()).trim(),
    lines: rows.map(function (r) { return { sku: r[0], qty: r[1], price: r[2] }; })
  };
}

/* ---------- Menu actions ---------- */

function menuCheckInvoice() {
  requireRole_('issueInvoice');
  var ui = SpreadsheetApp.getUi();
  var ctx = getContext_();
  var errs = checkInvoice(readIssueForm_(ctx), ctx);
  ui.alert(errs.length ? 'Not ready yet' : 'Ready to issue',
    errs.length ? errs.map(function (e) { return e.text; }).join('\n') : 'All checks passed.', ui.ButtonSet.OK);
}

function menuIssueInvoice() {
  requireRole_('issueInvoice');
  var ui = SpreadsheetApp.getUi();
  var ctx = getContext_();
  var input = readIssueForm_(ctx);
  var errs = checkInvoice(input, ctx);
  if (errs.length) {
    ui.alert('Not issued', errs.map(function (e) { return e.text; }).join('\n'), ui.ButtonSet.OK);
    return null;
  }
  var inv;
  try {
    inv = issueInvoice_(input, ctx);
  } catch (e) {
    ui.alert('Not issued', 'Someone else is issuing an invoice, or something went wrong. No number was used. Fix: wait a minute and try again.\n(' + e.message + ')', ui.ButtonSet.OK);
    return null;
  }
  clearIssueForm_();
  ui.alert('Issued ' + inv.number, inv.docType + ' for ' + inv.client.name + ': ' + formatMoney(inv.totals.gross) +
    '.\nNext: use the menu to save the PDF.', ui.ButtonSet.OK);
  return inv;
}

function clearIssueForm_() {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.issue);
  sh.getRange(FORM.firstLineRow, 1, FORM.lineCount, 3).clearContent();
}

/* ---------- Numbering with a lock ---------- */

/**
 * Takes the script lock, works out the next number, writes the log and register rows,
 * and only then saves the counter. If anything fails the counter is not moved, so no number is lost.
 * The log is also read for the highest number, so a repeat cannot happen even if the counter is lost.
 * Throws if the lock cannot be had within 30 seconds (nothing is written in that case).
 */
function issueInvoice_(input, ctx) {
  var locked = lockProblem(readReviews_(), normaliseDate(input.issueDate));
  if (locked) throw new Error(locked);
  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    var ss = SpreadsheetApp.getActive();
    var props = PropertiesService.getScriptProperties();
    var year = +normaliseDate(input.issueDate).slice(0, 4);
    var regSheet = ss.getSheetByName(SHEET.register);
    var existing = readTable_(regSheet).map(function (r) { return r['Invoice no']; });
    var counter = Number(props.getProperty('LAST_SEQ_' + year) || 0);
    var next = nextInvoiceNumber(year, counter, existing);
    var inv = buildInvoice(input, ctx, next.number);

    var logSheet = ss.getSheetByName(SHEET.log);
    var rows = inv.lines.map(function (l) {
      return [inv.number, inv.docType, isoToSheetDate_(inv.issueDate), isoToSheetDate_(inv.dueDate), inv.client.id, inv.client.name,
        l.sku, l.description, l.qty, penceToNumber(l.unitPence), penceToNumber(l.net), l.ratePct, penceToNumber(l.vat), penceToNumber(l.gross), isoToSheetDate_(inv.taxPoint)];
    });
    logSheet.getRange(logSheet.getLastRow() + 1, 1, rows.length, LOG_HEADER.length).setValues(rows);
    regSheet.appendRow([inv.number, inv.docType, isoToSheetDate_(inv.issueDate), isoToSheetDate_(inv.dueDate), inv.client.id, inv.client.name,
      penceToNumber(inv.totals.net), penceToNumber(inv.totals.vat), penceToNumber(inv.totals.gross), false, '']);
    SpreadsheetApp.flush();
    props.setProperty('LAST_SEQ_' + year, String(next.seq));
    return inv;
  } finally {
    lock.releaseLock();
  }
}

/* ---------- Rebuild an invoice from the log (for PDF and email) ---------- */

function invoiceFromLog_(number) {
  var ss = SpreadsheetApp.getActive();
  var rows = readTable_(ss.getSheetByName(SHEET.log)).filter(function (r) { return r['Invoice no'] === number; });
  if (!rows.length) return null;
  var first = rows[0];
  var ctx = getContext_();
  var client = findByKey(ctx.clients, 'id', first['Client ID']) || { id: first['Client ID'], name: first['Client'], email: '', terms: '', country: '' };
  var totals = { net: 0, vat: 0, gross: 0 }, byRate = {};
  var lines = rows.map(function (r) {
    var l = { sku: r['Product code'], description: r['Description'], qty: r['Quantity'], unitPence: toPence(r['Unit price']), ratePct: r['VAT rate %'],
      net: toPence(r['Amount excl. VAT']), vat: toPence(r['VAT']), gross: toPence(r['Total incl. VAT']) };
    totals.net += l.net; totals.vat += l.vat; totals.gross += l.gross;
    var k = String(l.ratePct);
    byRate[k] = byRate[k] || { ratePct: l.ratePct, net: 0, vat: 0 };
    byRate[k].net += l.net; byRate[k].vat += l.vat;
    return l;
  });
  var issue = cellDateIso_(first['Issue date']), due = cellDateIso_(first['Due date']);
  return {
    number: number, docType: first['Document type'], issueDate: issue, dueDate: due,
    terms: client.terms || (daysBetween(issue, due) + ' days'),
    client: { id: client.id, name: client.name, email: client.email, country: client.country, address: client.address || '' },
    taxPoint: cellDateIso_(first['Tax point']) || issue,
    lines: lines, totals: totals,
    vatSummary: Object.keys(byRate).map(function (k) { return byRate[k]; }).sort(function (a, b) { return b.ratePct - a.ratePct; })
  };
}

/* ---------- PDF to Drive ---------- */

function makePdfBlob_(inv) {
  var html = '<html><body>' + renderInvoiceHtml(inv) + '</body></html>';
  return Utilities.newBlob(html, 'text/html', inv.number + '.html').getAs('application/pdf').setName(inv.number + '.pdf');
}

function saveInvoicePdf_(number) {
  var inv = invoiceFromLog_(number);
  if (!inv) throw new Error('No invoice numbered ' + number + ' in the Sales log.');
  var folderId = PropertiesService.getScriptProperties().getProperty('INVOICE_FOLDER_ID');
  if (!folderId) throw new Error('INVOICE_FOLDER_ID is not set. Fix: add it under Project settings > Script properties.');
  var file = DriveApp.getFolderById(folderId).createFile(makePdfBlob_(inv));
  var reg = SpreadsheetApp.getActive().getSheetByName(SHEET.register);
  var rows = reg.getDataRange().getValues();
  for (var i = 1; i < rows.length; i++) {
    if (rows[i][0] === number) { reg.getRange(i + 1, 11).setValue(file.getUrl()); break; }
  }
  return file;
}

function menuSavePdf() {
  requireRole_('issueInvoice');
  var ui = SpreadsheetApp.getUi();
  var resp = ui.prompt('Save PDF', 'Invoice number, for example INV-2026-0050', ui.ButtonSet.OK_CANCEL);
  if (resp.getSelectedButton() !== ui.Button.OK) return;
  try {
    var file = saveInvoicePdf_(resp.getResponseText().trim());
    ui.alert('Saved', 'PDF saved to Drive: ' + file.getUrl(), ui.ButtonSet.OK);
  } catch (e) {
    ui.alert('Not saved', e.message, ui.ButtonSet.OK);
  }
}

/* ---------- Gmail draft (never sends) ---------- */

/** Makes a DRAFT with the PDF attached. A person must open Gmail and press Send. */
function createInvoiceDraft_(number) {
  var inv = invoiceFromLog_(number);
  if (!inv) throw new Error('No invoice numbered ' + number + ' in the Sales log.');
  if (!inv.client.email) throw new Error('The client has no email address. Fix: add one on the Clients and suppliers tab.');
  var body = 'Hello,\n\nPlease find attached ' + inv.docType.toLowerCase() + ' ' + inv.number + ' for ' + formatMoney(inv.totals.gross) +
    '.\nPayment is due on ' + formatUK(inv.dueDate) + '.\n\nKind regards\n' + COMPANY.name;
  return GmailApp.createDraft(inv.client.email, COMPANY.name + ': ' + inv.docType + ' ' + inv.number, body, { attachments: [makePdfBlob_(inv)] });
}

function menuCreateDraft() {
  requireRole_('issueInvoice');
  var ui = SpreadsheetApp.getUi();
  var resp = ui.prompt('Gmail draft', 'Invoice number, for example INV-2026-0050', ui.ButtonSet.OK_CANCEL);
  if (resp.getSelectedButton() !== ui.Button.OK) return;
  try {
    createInvoiceDraft_(resp.getResponseText().trim());
    ui.alert('Draft created', 'Open Gmail > Drafts to read it and press Send yourself. Nothing has been sent.', ui.ButtonSet.OK);
  } catch (e) {
    ui.alert('No draft made', e.message, ui.ButtonSet.OK);
  }
}

/* ---------- Number check ---------- */

function menuCheckNumbers() {
  requireRole_('issueInvoice');
  var ui = SpreadsheetApp.getUi();
  var nums = readTable_(SpreadsheetApp.getActive().getSheetByName(SHEET.register)).map(function (r) { return r['Invoice no']; });
  var probs = findNumberProblems(nums);
  ui.alert(probs.length ? 'Please look at these' : 'Numbers look fine',
    probs.length ? probs.map(function (p) { return p.type + ': ' + p.number; }).join('\n') + '\nFix: a gap may be a deleted row. Put it back, or note why in a comment.' : 'No repeats and no gaps.', ui.ButtonSet.OK);
}

/* ---------- Cash flow sheet (formulas, no script needed after set-up) ---------- */

function cashflowFormulas_() {
  var r = SHEET.register, s = SHEET.supplier;
  var first = 6, last = first + CASHFLOW_DAYS - 1;
  var rows = [];
  for (var i = 0; i < CASHFLOW_DAYS; i++) {
    var row = first + i;
    rows.push([
      i === 0 ? '=$B$2' : '=A' + (row - 1) + '+1',
      "=SUMIFS('" + r + "'!$I:$I,'" + r + "'!$D:$D,A" + row + ",'" + r + "'!$J:$J,FALSE)",
      "=SUMIFS('" + s + "'!$C:$C,'" + s + "'!$D:$D,A" + row + ",'" + s + "'!$F:$F,FALSE)",
      '=B' + row + '-C' + row,
      i === 0 ? '=$B$1+D' + row : '=E' + (row - 1) + '+D' + row,
      '=IF(MATCH(MIN($E$' + first + ':$E$' + last + '),$E$' + first + ':$E$' + last + ',0)=ROW()-' + (first - 1) + ',"Lowest point","")&IF(E' + row + '<0," Below zero","")'
    ]);
  }
  return { first: first, last: last, rows: rows };
}

function setupCashflowSheet() {
  requireRole_('editCash');
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(SHEET.cash) || ss.insertSheet(SHEET.cash);
  var f = cashflowFormulas_();
  sh.getRange('A1:A3').setValues([['Opening balance (type your bank balance)'], ['Start date'], ['Days shown']]);
  if (sh.getRange('B1').getValue() === '') sh.getRange('B1').setValue(0);
  sh.getRange('B2').setFormula('=TODAY()');
  sh.getRange('B3').setValue(CASHFLOW_DAYS);
  sh.getRange('A5:F5').setValues([['Date', 'Cash in', 'Cash out', 'Net cash flow', 'Closing balance', 'Flag']]);
  sh.getRange(f.first, 1, CASHFLOW_DAYS, 6).setFormulas(f.rows);
  var od = f.last + 3;
  sh.getRange(od, 1).setValue('Overdue and unpaid (not in the running balance)');
  sh.getRange(od + 1, 1).setFormula("=IFERROR(FILTER({'" + SHEET.register + "'!$A$2:$A,'" + SHEET.register + "'!$F$2:$F,'" + SHEET.register + "'!$D$2:$D,'" + SHEET.register + "'!$I$2:$I},'" +
    SHEET.register + "'!$D$2:$D<$B$2,'" + SHEET.register + "'!$D$2:$D<>\"\",'" + SHEET.register + "'!$J$2:$J=FALSE),\"Nothing overdue\")");
  sh.getRange(od + 8, 1).setValue('Supplier bills overdue');
  sh.getRange(od + 9, 1).setFormula("=IFERROR(FILTER({'" + SHEET.supplier + "'!$A$2:$A,'" + SHEET.supplier + "'!$B$2:$B,'" + SHEET.supplier + "'!$D$2:$D,'" + SHEET.supplier + "'!$C$2:$C},'" +
    SHEET.supplier + "'!$D$2:$D<$B$2,'" + SHEET.supplier + "'!$D$2:$D<>\"\",'" + SHEET.supplier + "'!$F$2:$F=FALSE),\"Nothing overdue\")");
  return f;
}


/* ===================== Payments ===================== */

function readPayments_() {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.payments);
  if (!sh) return [];
  return readTable_(sh).map(function (r) {
    return { id: String(r['Payment ID']), invoice: String(r['Invoice no']), date: cellDateIso_(r['Payment date']), amountPence: toPence(r['Amount']), method: r['Method'], reason: r['Reason'] ? String(r['Reason']) : '' };
  });
}

/** Every invoice in the register, rebuilt from the Sales log lines. */
function readInvoices_() {
  var reg = readTable_(SpreadsheetApp.getActive().getSheetByName(SHEET.register));
  return reg.map(function (r) { return invoiceFromLog_(r['Invoice no']); }).filter(function (i) { return i; });
}

function readPaymentForm_() {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.payForm);
  return {
    invoice: String(sh.getRange(PAYFORM.invoiceCell).getValue()).trim(),
    date: cellDateIso_(sh.getRange(PAYFORM.dateCell).getValue()) || '',
    amount: sh.getRange(PAYFORM.amountCell).getValue(),
    method: String(sh.getRange(PAYFORM.methodCell).getValue()).trim()
  };
}

/**
 * Records one payment (a part payment is fine) and marks the register line Paid when nothing is owed.
 * Takes the script lock so two people cannot get the same Payment ID. Returns the payment, or throws.
 */
function recordPayment_(input) {
  var locked = lockProblem(readReviews_(), cellDateIso_(input.date) || normaliseDate(input.date));
  if (locked) throw new Error(locked);
  var invoices = readInvoices_(), payments = readPayments_();
  var errs = checkPayment(input, invoices, payments, todayIso_());
  if (errs.length) { var e = new Error(errs.map(function (x) { return x.text; }).join('\n')); e.checks = errs; throw e; }
  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    payments = readPayments_();
    errs = checkPayment(input, invoices, payments, todayIso_());
    if (errs.length) { var e2 = new Error(errs.map(function (x) { return x.text; }).join('\n')); e2.checks = errs; throw e2; }
    var pay = buildPayment(input, payments);
    var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.payments);
    sh.appendRow([pay.id, pay.invoice, isoToSheetDate_(pay.date), pay.amountPence / 100, pay.method]);
    var inv = findByKey(invoices, 'number', pay.invoice);
    if (outstandingPence(inv, payments.concat([pay])) <= 0) markRegisterPaid_(pay.invoice);
    return pay;
  } finally {
    lock.releaseLock();
  }
}

/* ---------- Month-end review, lock, credit notes and adjustments ----------
 * Reviewing a month locks it: no invoice or payment can be dated inside it. A later change is a credit note
 * (kept as a row on the Payments sheet with method "Credit note" and a reason) or an adjustment (Adjustments sheet).
 */
function readReviews_() {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.reviews), out = {};
  if (!sh) return out;
  readTable_(sh).forEach(function (r) { var snap = null; try { snap = r['Snapshot'] ? JSON.parse(r['Snapshot']) : null; } catch (e) { snap = null; } out[String(r['Month'])] = { by: r['Reviewed by'], date: cellDateIso_(r['Date']), note: r['Note'] || '', early: r['Closed early'] === true || r['Closed early'] === 'TRUE', snapshot: snap }; });
  return out;
}
function readAdjustments_() {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.adjustments);
  if (!sh) return [];
  return readTable_(sh).map(function (r) { return { month: String(r['Month']), amountPence: toPence(r['Amount']), reason: String(r['Reason'] || ''), by: r['By'], date: cellDateIso_(r['Date']) }; });
}
function ensureSheet_(name, header) {
  var ss = SpreadsheetApp.getActive(), sh = ss.getSheetByName(name);
  if (!sh) { sh = ss.insertSheet(name); sh.appendRow(header); }
  return sh;
}
/** Credit note on an issued invoice. A reason is required. Allowed in a locked month: this is the way to change it. */
function creditNote_(input) {
  var user = requireRole_('creditNote');
  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    var res = makeCreditNote({ invoices: readInvoices_(), payments: readPayments_(), invoice: input.invoice, amount: input.amount, reason: input.reason, date: todayIso_(), by: user.name });
    if (!res.ok) throw new Error(res.problems.join('\n'));
    var c = res.credit;
    ensureSheet_(SHEET.payments, PAYMENTS_HEADER).appendRow([c.id, c.invoice, isoToSheetDate_(c.date), c.amountPence / 100, c.method, c.reason]);
    return c;
  } finally { lock.releaseLock(); }
}
function menuCreditNote() {
  requireRole_('creditNote');
  var ui = SpreadsheetApp.getUi();
  var a = ui.prompt('Credit note', 'Invoice number, amount and reason, separated by commas. For example: INV-2026-0050, 12.50, Damaged in transit', ui.ButtonSet.OK_CANCEL);
  if (a.getSelectedButton() !== ui.Button.OK) return null;
  var bits = String(a.getResponseText()).split(',');
  try {
    var c = creditNote_({ invoice: bits[0].trim(), amount: (bits[1] || '').trim(), reason: bits.slice(2).join(',').trim() });
    ui.alert('Credit note made', c.id + ': ' + formatMoney(c.amountPence) + ' against ' + c.invoice + '.', ui.ButtonSet.OK);
    return c;
  } catch (e) { ui.alert('Not made', e.message, ui.ButtonSet.OK); return null; }
}
/** Owner or accountant marks the month as reviewed. This locks the month. */
function reviewPack_(month, note, early) {
  var user = requireRole_('reviewPack');
  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    var r = buildReports_(month);
    var res = reviewPack({ month: r.pack.month, me: r.pack, by: user.name, today: todayIso_(), reviews: readReviews_(), note: note, early: !!early });
    if (!res.ok) throw new Error(res.problems.join('\n'));
    var rv = res.reviews[r.pack.month];
    ensureSheet_(SHEET.reviews, REVIEWS_HEADER).appendRow([r.pack.month, rv.by, isoToSheetDate_(rv.date), rv.note, !!rv.early, JSON.stringify(rv.snapshot)]);
    return rv;
  } finally { lock.releaseLock(); }
}
function menuMarkReviewed() {
  requireRole_('reviewPack');
  var ui = SpreadsheetApp.getUi();
  var note = '', month = monthOf(todayIso_()), early = todayIso_() < reviewFrom(month);
  var r = buildReports_();
  if (early) {
    var e = ui.prompt('Close the month early', 'You can review this pack from ' + formatUK(reviewFrom(month)) + '. To close it now, write why.', ui.ButtonSet.OK_CANCEL);
    if (e.getSelectedButton() !== ui.Button.OK) return null;
    note = e.getResponseText();
  } else if (r.pack.ready < r.pack.total) {
    var a = ui.prompt('Mark as reviewed', r.pack.total - r.pack.ready + ' item(s) still need a fix. Write why it is fine to go ahead.', ui.ButtonSet.OK_CANCEL);
    if (a.getSelectedButton() !== ui.Button.OK) return null;
    note = a.getResponseText();
  }
  try {
    var rv = reviewPack_(undefined, note, early);
    ui.alert('Reviewed and locked', 'The pack was marked as reviewed by ' + rv.by + '. That month is now locked and its figures are frozen. A later change needs a credit note or an adjustment with a reason.', ui.ButtonSet.OK);
    return rv;
  } catch (e2) { ui.alert('Not reviewed', e2.message, ui.ButtonSet.OK); return null; }
}
/** Owner only. A correction to a locked month, with a reason. It shows on the pack. */
function adjustPack_(month, amount, reason) {
  var user = requireRole_('adjustPack');
  var res = makeAdjustment({ month: month, amount: amount, reason: reason, by: user.name, date: todayIso_() });
  if (!res.ok) throw new Error(res.problems.join('\n'));
  var a = res.adjustment;
  ensureSheet_(SHEET.adjustments, ADJUSTMENTS_HEADER).appendRow([a.month, a.amountPence / 100, a.reason, a.by, isoToSheetDate_(a.date)]);
  return a;
}

function markRegisterPaid_(number) {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.register);
  var values = sh.getDataRange().getValues();
  var col = values[0].indexOf('Paid') + 1;
  for (var i = 1; i < values.length; i++) if (values[i][0] === number) { sh.getRange(i + 1, col).setValue(true); return; }
}

function menuRecordPayment() {
  requireRole_('recordPayment');
  var ui = SpreadsheetApp.getUi();
  try {
    var pay = recordPayment_(readPaymentForm_());
    ui.alert('Payment recorded', pay.id + ': ' + formatMoney(pay.amountPence) + ' against ' + pay.invoice + '.', ui.ButtonSet.OK);
  } catch (e) {
    ui.alert('Not recorded', e.message, ui.ButtonSet.OK);
  }
}

/* ---------- Reminder drafts (never sent) ---------- */

/** Makes a Gmail DRAFT for each overdue invoice whose client has an email address. A person reads and sends them. */
function createReminderDrafts_() {
  var invoices = readInvoices_(), payments = readPayments_(), today = todayIso_();
  var ag = buildAgeing(invoices, payments, today), made = [], skipped = [];
  ag.rows.forEach(function (r) {
    if (r.daysLate < 1) return;
    var inv = findByKey(invoices, 'number', r.number);
    if (!inv.client.email) { skipped.push(r.number); return; }
    var t = reminderText(inv, r.owedPence, today, COMPANY.name);
    GmailApp.createDraft(inv.client.email, t.subject, t.body);
    made.push(r.number);
  });
  return { made: made, skipped: skipped };
}

function menuReminderDrafts() {
  requireRole_('sendReminders');
  var ui = SpreadsheetApp.getUi();
  var r = createReminderDrafts_();
  ui.alert(r.made.length ? 'Reminder drafts made' : 'No reminders needed',
    (r.made.length ? r.made.length + ' draft(s) are in Gmail > Drafts. Read each one and press Send yourself. Nothing has been sent.\n' + r.made.join(', ') : 'Nothing is overdue.') +
    (r.skipped.length ? '\nNo email address for: ' + r.skipped.join(', ') + '. Fix: add one on the Clients and suppliers tab.' : ''), ui.ButtonSet.OK);
  return r;
}

/* ===================== Price list import ===================== */

/** The pasted rows on the "Price list import" sheet, as tab-separated text. */
function importText_() {
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.importSheet);
  if (!sh) return '';
  return sh.getDataRange().getValues().filter(function (r) { return r.join('') !== ''; })
    .map(function (r) { return r.map(function (c) { return String(c).replace(/[\t\n\r]/g, ' '); }).join('\t'); }).join('\n');
}

function productCategories_() {
  var cats = PRODUCT_CATEGORIES.slice();
  readTable_(SpreadsheetApp.getActive().getSheetByName(SHEET.products)).forEach(function (r) { if (r['Category'] && cats.indexOf(r['Category']) < 0) cats.push(r['Category']); });
  return cats;
}

function menuCheckImport() {
  requireRole_('editProducts');
  var ui = SpreadsheetApp.getUi();
  var r = checkPriceList(importText_(), productCategories_());
  ui.alert(r.ok ? 'Data checks passed' : 'Data checks: ' + r.problems.length + ' to fix',
    r.ok ? r.rows.length + ' products are ready. Use "Approve the price list import".' : r.problems.map(function (p) { return p.text; }).join('\n'), ui.ButtonSet.OK);
  return r;
}

/** Updates the Product list only when every check passes. Nothing is written otherwise. */
function approveImport_() {
  var r = checkPriceList(importText_(), productCategories_());
  if (!r.ok) return { ok: false, problems: r.problems };
  var sh = SpreadsheetApp.getActive().getSheetByName(SHEET.products);
  var values = sh.getDataRange().getValues(), head = values[0], added = 0, updated = 0;
  var col = function (n) { return head.indexOf(n); };
  r.rows.forEach(function (row) {
    var at = -1;
    for (var i = 1; i < values.length; i++) if (String(values[i][col('Product code')]).toUpperCase() === row.sku) at = i;
    var rec = [];
    head.forEach(function (h, j) {
      rec[j] = h === 'Product code' ? row.sku : h === 'Name' ? row.name : h === 'Category' ? row.category : h === 'Size' ? row.size : h === 'Colour' ? row.colour :
        h === 'Unit price' ? row.pricePence / 100 : h === 'VAT rate %' ? row.vatRate : h === 'Image' && row.image ? row.image : (at >= 0 ? values[at][j] : '');
    });
    if (at >= 0) { sh.getRange(at + 1, 1, 1, head.length).setValues([rec]); values[at] = rec; updated++; }
    else { sh.appendRow(rec); values.push(rec); added++; }
  });
  return { ok: true, added: added, updated: updated };
}

function menuApproveImport() {
  requireRole_('editProducts');
  var ui = SpreadsheetApp.getUi();
  var r = approveImport_();
  ui.alert(r.ok ? 'Price list updated' : 'Not imported',
    r.ok ? r.added + ' added, ' + r.updated + ' updated.' : r.problems.map(function (p) { return p.text; }).join('\n') + '\nNothing was changed.', ui.ButtonSet.OK);
  return r;
}

/* ===================== Reports ===================== */

function putSheet_(name, rows) {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(name) || ss.insertSheet(name);
  sh.clear();
  var width = rows.reduce(function (m, r) { return Math.max(m, r.length); }, 1);
  var padded = rows.map(function (r) { var o = r.slice(); while (o.length < width) o.push(''); return o; });
  sh.getRange(1, 1, padded.length, width).setValues(padded);
  return sh;
}

/** Writes the four report sheets from the Sales log, Payments and Supplier invoices. */
function buildReports_(month) {
  var today = todayIso_(); month = month || monthOf(today);
  var invoices = readInvoices_(), payments = readPayments_();
  var ag = buildAgeing(invoices, payments, today);
  putSheet_(SHEET.ageing, [['Invoice no', 'Client', 'Due date', 'Days overdue', 'Amount due', 'Band']].concat(ag.rows.map(function (r) {
    return [r.number, r.client, isoToSheetDate_(r.due), r.daysLate < 0 ? 0 : r.daysLate, r.owedPence / 100, AGEING_BANDS.filter(function (b) { return b.key === r.band; })[0].label];
  })));
  var vs = buildVatSummary(invoices, month, readTable_(SpreadsheetApp.getActive().getSheetByName(SHEET.supplier)).map(function (r) { return { date: cellDateIso_(r['Invoice date']) || '', vatPence: toPence(r['VAT']) || 0 }; }));
  var vrows = [['Month', month], ['', ''], ['VAT rate %', 'Total excl. VAT', 'VAT']];
  vs.byRate.forEach(function (r) { vrows.push([r.ratePct, r.net / 100, r.vat / 100]); });
  vrows.push(['Overseas sales (no VAT charged)', vs.overseasNetPence / 100, 0], ['Total', vs.totalNetPence / 100, vs.totalVatPence / 100], ['', '', ''], ['Output VAT', '', vs.outputVatPence / 100], ['Input VAT', '', vs.inputVatPence / 100], ['Net VAT due', '', vs.netVatDuePence / 100]);
  putSheet_(SHEET.vat, vrows);
  var sb = buildSalesBy(invoices, month);
  var srows = [['Client', 'Invoices', 'Amount excl. VAT']];
  sb.byClient.forEach(function (c) { srows.push([c.name, c.invoices, c.netPence / 100]); });
  srows.push(['', '', ''], ['Product code', 'Quantity', 'Amount excl. VAT']);
  sb.byProduct.forEach(function (p) { srows.push([p.sku, p.qty, p.netPence / 100]); });
  putSheet_(SHEET.sales, srows);
  var ss = SpreadsheetApp.getActive();
  var bills = readTable_(ss.getSheetByName(SHEET.supplier)).map(function (r) { return { due: cellDateIso_(r['Due date']), check: r['Check'] === 'Check', date: cellDateIso_(r['Invoice date']) || '', vatPence: toPence(r['VAT']) || 0 }; });
  var clients = readTable_(ss.getSheetByName(SHEET.parties)).filter(function (r) { return r['Type'] === 'Client'; }).map(function (r) { return { name: r['Name'], country: r['Country'] }; });
  var me = buildMonthEnd({ month: month, today: today, invoices: invoices, payments: payments, bills: bills, clients: clients, adjustments: readAdjustments_() });
  putSheet_(SHEET.pack, [['Item', 'Where it comes from', 'What is in it', 'Status', 'Note']].concat(me.rows.map(function (r) { return [r.item, r.source, r.detail, r.status, r.note]; })));
  return { ageing: ag, vat: vs, sales: sb, pack: me };
}

function menuBuildReports() {
  requireRole_('viewReports');
  var ui = SpreadsheetApp.getUi();
  var r = buildReports_();
  ui.alert('Reports built', 'Month-end pack: ' + r.pack.ready + ' of ' + r.pack.total + ' items are ready. Open the "Month-end pack" sheet to see the rest.', ui.ButtonSet.OK);
  return r;
}

/** Makes a Gmail DRAFT for the accountant once every month-end item is Ready. It never sends anything.
 * The address comes from the Script property ACCOUNTANT_EMAIL. */
function menuDraftPackEmail() {
  requireRole_('emailPack');
  var ui = SpreadsheetApp.getUi();
  var r = buildReports_();
  if (r.pack.ready < r.pack.total) {
    ui.alert('Not ready yet', r.pack.ready + ' of ' + r.pack.total + ' items are ready. Fix: open the "Month-end pack" sheet and clear every item marked Needs a fix.', ui.ButtonSet.OK);
    return null;
  }
  var to = PropertiesService.getScriptProperties().getProperty('ACCOUNTANT_EMAIL');
  if (!to) throw new Error('ACCOUNTANT_EMAIL is not set. Fix: add it under Project settings > Script properties.');
  GmailApp.createDraft(to, COMPANY.name + ': month-end pack', 'Hello,\n\nThe month-end pack is ready. All ' + r.pack.total + ' items have been checked. The VAT summary, aged receivables and sales reports are in the spreadsheet.\n\nThank you,\n' + COMPANY.name);
  ui.alert('Draft created', 'A draft is in Gmail > Drafts. Read it and press Send yourself. Nothing has been sent.', ui.ButtonSet.OK);
  return to;
}

/* ---------- Product images ----------
 * Where the pictures live: one Drive folder called "Product images". Its ID goes in the Script property
 * PRODUCT_IMAGE_FOLDER_ID. Each picture is named by product code, for example BX-KRAFT-M-NAT.jpg.
 * The "Image" column on the Product list (and on the Price list import sheet) holds that file name.
 * The code below only checks that each named file is in the folder, is a JPEG or PNG, and is 2 MB or less.
 * It uses Folder.getFilesByName, Folder.getFiles, File.getMimeType, File.getSize and File.getName,
 * which are in Google's Drive service reference. It has only been run against a mock.
 */
function productImageFolder_() {
  var id = PropertiesService.getScriptProperties().getProperty('PRODUCT_IMAGE_FOLDER_ID');
  if (!id) throw new Error('PRODUCT_IMAGE_FOLDER_ID is not set. Fix: add it under Project settings > Script properties.');
  return DriveApp.getFolderById(id);
}

/** Checks every file name in the Image column against the Product images folder. Returns a list of messages. */
function checkProductImages_() {
  var folder = productImageFolder_(), problems = [], named = {};
  var rows = readTable_(SpreadsheetApp.getActive().getSheetByName(SHEET.products));
  rows.forEach(function (r, i) {
    var name = String(r['Image'] || '').trim();
    if (!name) return;
    named[name.toLowerCase()] = true;
    var it = folder.getFilesByName(name);
    if (!it.hasNext()) { problems.push('Row ' + (i + 2) + ': the image file ' + name + ' is not in the Product images folder. Fix: upload it there, or clear the Image cell.'); return; }
    var f = it.next();
    checkImageFile({ name: f.getName(), type: f.getMimeType(), size: f.getSize() }).forEach(function (m) { problems.push('Row ' + (i + 2) + ': ' + m); });
  });
  var all = folder.getFiles();
  while (all.hasNext()) {
    var g = all.next();
    if (!named[g.getName().toLowerCase()]) problems.push('The image ' + g.getName() + ' matches no row. Fix: put its exact file name in the Image column, or remove it from the folder.');
  }
  return problems;
}

function menuCheckImages() {
  requireRole_('editProducts');
  var ui = SpreadsheetApp.getUi(), p = checkProductImages_();
  ui.alert(p.length ? 'Product images: ' + p.length + ' to fix' : 'Product images checked', p.length ? p.join('\n') : 'Every image is in the folder and is the right type and size.', ui.ButtonSet.OK);
  return p;
}
