/**
 * Linden and Moss Supplies (demo build with made-up data)
 * Core.gs: the shared rules. No Google services in here, only plain maths and text.
 * The same file is used by the Apps Script project, the Node tests and the demo page.
 * Money is held as whole pence (integers) so that sums never drift.
 */

var CORE_VERSION = '1.0';
var MAX_QTY = 99999;
var CASHFLOW_DAYS = 13;
var DOC_TAX = 'VAT invoice';
var DOC_EXPORT = 'Export invoice';
/* Country list and VAT treatment, in one place. Edit here to add a country.
   Local = charge UK VAT (VAT invoice). EU and Outside EU = no VAT charged (Export invoice). */
var COUNTRIES = {
  'United Kingdom': 'Local',
  'Ireland': 'EU', 'Germany': 'EU', 'France': 'EU', 'Netherlands': 'EU', 'Spain': 'EU',
  'United States': 'Outside EU', 'Canada': 'Outside EU', 'Australia': 'Outside EU'
};
function countryList() { return Object.keys(COUNTRIES); }
/** 'Local', 'EU' or 'Outside EU' for a country name; null if blank or not on the list. */
function vatTreatmentFor(country) {
  return Object.prototype.hasOwnProperty.call(COUNTRIES, country) ? COUNTRIES[country] : null;
}
var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
var WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/* ---------- Money ---------- */

/** Turns 12.5, "12.50", "£1,234.5" into whole pence. Returns null if it is not a clean amount. */
function toPence(v) {
  if (typeof v === 'number') {
    if (!isFinite(v)) return null;
    var sign = v < 0 ? -1 : 1;
    return sign * Math.round(Math.abs(v) * 100 + 1e-7);
  }
  if (typeof v !== 'string') return null;
  var s = v.replace(/[£\s,]/g, '');
  if (!/^-?\d+(\.\d{1,2})?$/.test(s)) return null;
  var neg = s.charAt(0) === '-';
  if (neg) s = s.slice(1);
  var parts = s.split('.');
  var pence = parseInt(parts[0], 10) * 100 + (parts[1] ? parseInt((parts[1] + '0').slice(0, 2), 10) : 0);
  return neg ? -pence : pence;
}

function penceToNumber(p) { return p / 100; }

function formatMoney(pence) {
  var neg = pence < 0;
  var abs = Math.abs(pence);
  var pounds = String(Math.floor(abs / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  var pp = String(abs % 100);
  if (pp.length < 2) pp = '0' + pp;
  return (neg ? '-' : '') + '£' + pounds + '.' + pp;
}

/** VAT on a net amount in pence, rounded half up to the nearest penny. ratePct can be 20, 5, 0, 12.5. */
function vatPence(netPence, ratePct) {
  if (typeof ratePct !== 'number' || !isFinite(ratePct) || ratePct < 0 || ratePct > 100) return null;
  var rate100 = Math.round(ratePct * 100);
  var sign = netPence < 0 ? -1 : 1;
  return sign * Math.floor((Math.abs(netPence) * rate100 + 5000) / 10000);
}

function lineAmounts(qty, unitPence, ratePct, chargeVat) {
  var net = qty * unitPence;
  var vat = chargeVat ? vatPence(net, ratePct) : 0;
  return { net: net, vat: vat, gross: net + vat };
}

/* ---------- Quantities and country ---------- */

function parseQty(v) {
  if (v === null || v === undefined) return { ok: false, reason: 'missing' };
  var s = String(v).trim();
  if (s === '') return { ok: false, reason: 'missing' };
  if (!/^-?\d+(\.\d+)?$/.test(s)) return { ok: false, reason: 'notnumber' };
  var n = Number(s);
  if (Math.floor(n) !== n) return { ok: false, reason: 'notwhole' };
  if (n < 1) return { ok: false, reason: 'toosmall' };
  if (n > MAX_QTY) return { ok: false, reason: 'toobig' };
  return { ok: true, value: n };
}

/** UK clients (Local) get a VAT invoice. EU and Outside EU get an Export invoice. Anything else is not allowed. */
function docTypeFor(country) {
  var t = vatTreatmentFor(country);
  if (t === 'Local') return DOC_TAX;
  if (t === 'EU' || t === 'Outside EU') return DOC_EXPORT;
  return null;
}

/** "30 days" -> 30, "Due on receipt" -> 0. Anything else -> null. */
function parseTerms(text) {
  if (text === null || text === undefined) return null;
  var s = String(text).trim().toLowerCase();
  if (s === 'due on receipt' || s === 'on receipt') return 0;
  var m = /^(\d{1,3})\s*days?$/.exec(s);
  return m ? parseInt(m[1], 10) : null;
}

/* ---------- Dates (all dates travel as "YYYY-MM-DD" text, worked out in UTC so clock changes cannot shift a day) ---------- */

function pad2(n) { return (n < 10 ? '0' : '') + n; }

/** Strict check. Returns the same text if it is a real calendar date, otherwise null. */
function parseISODate(s) {
  if (typeof s !== 'string') return null;
  var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s.trim());
  if (!m) return null;
  var y = +m[1], mo = +m[2], d = +m[3];
  var t = new Date(Date.UTC(y, mo - 1, d));
  if (t.getUTCFullYear() !== y || t.getUTCMonth() !== mo - 1 || t.getUTCDate() !== d) return null;
  return m[1] + '-' + m[2] + '-' + m[3];
}

/** Accepts "2026-12-14", "14/12/2026" (UK order) or a Date object (read with its local parts). */
function normaliseDate(v) {
  if (Object.prototype.toString.call(v) === '[object Date]') {
    if (isNaN(v.getTime())) return null;
    return parseISODate(v.getFullYear() + '-' + pad2(v.getMonth() + 1) + '-' + pad2(v.getDate()));
  }
  if (typeof v !== 'string') return null;
  var s = v.trim();
  var uk = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(s);
  if (uk) return parseISODate(uk[3] + '-' + pad2(+uk[2]) + '-' + pad2(+uk[1]));
  return parseISODate(s);
}

function dayNumber(iso) {
  var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  return Math.round(Date.UTC(+m[1], +m[2] - 1, +m[3]) / 86400000);
}

function addDays(iso, n) {
  var t = new Date((dayNumber(iso) + n) * 86400000);
  return t.getUTCFullYear() + '-' + pad2(t.getUTCMonth() + 1) + '-' + pad2(t.getUTCDate());
}

/** Whole days from a to b (b minus a). */
function daysBetween(a, b) { return dayNumber(b) - dayNumber(a); }

function weekdayOf(iso) { return WEEKDAYS[new Date(dayNumber(iso) * 86400000).getUTCDay()]; }

function formatUK(iso, withWeekday) {
  var p = iso.split('-');
  var core = parseInt(p[2], 10) + ' ' + MONTHS[parseInt(p[1], 10) - 1] + ' ' + p[0];
  return withWeekday ? weekdayOf(iso) + ' ' + core : core;
}

function dueDate(issueIso, termsText) {
  var days = parseTerms(termsText);
  if (days === null || !parseISODate(issueIso)) return null;
  return addDays(issueIso, days);
}

/* ---------- Invoice numbers ---------- */

function formatInvoiceNumber(year, seq) {
  var s = String(seq);
  while (s.length < 4) s = '0' + s;
  return 'INV-' + year + '-' + s;
}

function parseInvoiceNumber(text) {
  var m = /^INV-(\d{4})-(\d{4,})$/.exec(String(text || '').trim());
  return m ? { year: +m[1], seq: parseInt(m[2], 10) } : null;
}

/**
 * Next number for a year. Looks at BOTH the saved counter and every number already logged,
 * and takes the higher. So a lost counter or a deleted log row can never cause a repeat.
 */
function nextInvoiceNumber(year, counterSeq, existingNumbers) {
  var top = Number(counterSeq) > 0 ? Math.floor(Number(counterSeq)) : 0;
  (existingNumbers || []).forEach(function (n) {
    var p = parseInvoiceNumber(n);
    if (p && p.year === year && p.seq > top) top = p.seq;
  });
  return { seq: top + 1, number: formatInvoiceNumber(year, top + 1) };
}

/** Reports repeats and gaps in a list of numbers. Used by "Check invoice numbers" in the menu.
 *  A year's list may start at any number (the Sheet may have been started part-way through the year),
 *  so gaps are looked for between the lowest and the highest number seen. */
function findNumberProblems(numbers) {
  var out = [];
  var byYear = {};
  var seen = {};
  numbers.forEach(function (n) {
    var p = parseInvoiceNumber(n);
    if (!p) { out.push({ type: 'badformat', number: n }); return; }
    if (seen[n]) { out.push({ type: 'repeat', number: n }); return; }
    seen[n] = true;
    (byYear[p.year] = byYear[p.year] || []).push(p.seq);
  });
  Object.keys(byYear).forEach(function (y) {
    var seqs = byYear[y].sort(function (a, b) { return a - b; });
    for (var i = seqs[0]; i <= seqs[seqs.length - 1]; i++) {
      if (seqs.indexOf(i) === -1) out.push({ type: 'gap', number: formatInvoiceNumber(+y, i) });
    }
  });
  return out;
}

/* ---------- Checks before issuing ---------- */

function findByKey(list, key, value) {
  var v = String(value === null || value === undefined ? '' : value).trim().toLowerCase();
  if (v === '') return null;
  for (var i = 0; i < list.length; i++) {
    if (String(list[i][key]).trim().toLowerCase() === v) return list[i];
  }
  return null;
}

/**
 * input: { clientId, issueDate, lines: [{ sku, qty, price }] }
 * ctx:   { products: [{sku, name, pricePence, vatRate}], clients: [{id, name, terms, country}], today }
 * Returns a list of { line, text }. An empty list means it is fine to issue.
 */
function checkInvoice(input, ctx) {
  var errs = [];
  function add(line, text) { errs.push({ line: line, text: text }); }

  var client = findByKey(ctx.clients, 'id', input.clientId);
  if (!input.clientId) {
    add(0, 'No client chosen. Fix: pick a client from the list.');
  } else if (!client) {
    add(0, 'That client is not on the Clients and suppliers tab. Fix: pick one from the list or add them first.');
  } else {
    if (!docTypeFor(client.country)) {
      add(0, client.name + ' has no country set. Fix: pick a country from the list on the Clients and suppliers tab.');
    }
    if (parseTerms(client.terms) === null) {
      add(0, client.name + ' has payment terms we cannot read. Fix: write them like "30 days" or "Due on receipt".');
    }
  }

  var issue = normaliseDate(input.issueDate);
  if (!issue) {
    add(0, 'The invoice date is missing or is not a real date. Fix: pick a date such as 2026-12-14.');
  } else if (ctx.today) {
    var age = daysBetween(issue, ctx.today);
    if (age < 0) add(0, 'The invoice date is in the future. Fix: use today\'s date or an earlier one.');
    else if (age > 30) add(0, 'The invoice date is more than 30 days ago. Fix: use a recent date so the number order stays sensible.');
  }

  var used = 0;
  var seenSku = {};
  (input.lines || []).forEach(function (ln, i) {
    var n = i + 1;
    var skuText = String(ln.sku === undefined || ln.sku === null ? '' : ln.sku).trim();
    var qtyText = String(ln.qty === undefined || ln.qty === null ? '' : ln.qty).trim();
    var priceText = String(ln.price === undefined || ln.price === null ? '' : ln.price).trim();
    if (skuText === '' && qtyText === '' && priceText === '') return; // empty row, ignore
    used++;
    var prod = null;
    if (skuText === '') {
      add(n, 'Line ' + n + ': no product chosen. Fix: pick a product code from the list.');
    } else {
      prod = findByKey(ctx.products, 'sku', skuText);
      if (!prod) add(n, 'Line ' + n + ': "' + skuText + '" is not on the Product list. Fix: pick a code from the list or add the product first.');
      else {
        var key = prod.sku.toLowerCase();
        if (seenSku[key]) add(n, 'Line ' + n + ': ' + prod.sku + ' is already on line ' + seenSku[key] + '. Fix: combine them into one line.');
        else seenSku[key] = n;
        if (typeof prod.vatRate !== 'number' || !isFinite(prod.vatRate) || prod.vatRate < 0) {
          add(n, 'Line ' + n + ': ' + prod.sku + ' has no VAT rate. Fix: add one on the Product list.');
        }
      }
    }
    var q = parseQty(qtyText);
    if (!q.ok) {
      var why = {
        missing: 'quantity is missing. Fix: type how many, for example 12.',
        notnumber: 'quantity "' + qtyText + '" is not a number. Fix: type digits only, for example 12.',
        notwhole: 'quantity must be a whole number. Fix: round it, for example 12.',
        toosmall: 'quantity must be at least 1. Fix: type 1 or more.',
        toobig: 'quantity is too large (over ' + MAX_QTY + '). Fix: check for a typing slip.'
      }[q.reason];
      add(n, 'Line ' + n + ': ' + why);
    }
    if (priceText !== '') {
      var pp = toPence(priceText);
      if (pp === null) add(n, 'Line ' + n + ': unit price "' + priceText + '" is not an amount. Fix: type it like 4.50.', 'price');
      else if (pp <= 0) add(n, 'Line ' + n + ': unit price is zero or less. Fix: type the real unit price, or clear the box to use the Product list unit price.');
    } else if (prod && prod.pricePence <= 0) {
      add(n, 'Line ' + n + ': the Product list unit price for ' + prod.sku + ' is zero. Fix: type a unit price here or correct the Product list.');
    }
  });
  if (used === 0) add(0, 'There are no product lines. Fix: add at least one line.');
  return errs;
}

/* ---------- Building an invoice ---------- */

/** Call only after checkInvoice returns no errors. */
/**
 * Amount excl. VAT for one entry line: quantity times unit price, in whole pence.
 * Null when it cannot be known yet (unknown product, bad quantity, bad or zero price).
 */
function lineAmountPence(ln, ctx) {
  var prod = findByKey(ctx.products, 'sku', String(ln.sku || '').trim());
  var q = parseQty(ln.qty);
  if (!prod || !q.ok) return null;
  var priceText = String(ln.price === undefined || ln.price === null ? '' : ln.price).trim();
  var unit = priceText === '' ? prod.pricePence : toPence(priceText);
  if (unit === null || unit <= 0) return null;
  return q.value * unit;
}

/**
 * VAT rate (a number, in percent) that the invoice will use for this product and client.
 * Overseas clients (EU and Outside EU) get 0. With no client or country yet, the product's own rate.
 * Null for an unknown product.
 */
function lineVatRatePct(sku, ctx, clientId) {
  var prod = findByKey(ctx.products, 'sku', String(sku || '').trim());
  if (!prod || typeof prod.vatRate !== 'number' || !isFinite(prod.vatRate)) return null;
  var client = findByKey(ctx.clients, 'id', clientId);
  var treatment = client ? vatTreatmentFor(client.country) : null;
  return treatment && treatment !== 'Local' ? 0 : prod.vatRate;
}

function buildInvoice(input, ctx, number) {
  var client = findByKey(ctx.clients, 'id', input.clientId);
  var docType = docTypeFor(client.country);
  var chargeVat = docType === DOC_TAX;
  var issue = normaliseDate(input.issueDate);
  var lines = [];
  var totals = { net: 0, vat: 0, gross: 0 };
  var byRate = {};
  input.lines.forEach(function (ln) {
    var skuText = String(ln.sku || '').trim();
    if (skuText === '' && String(ln.qty || '').trim() === '') return;
    var prod = findByKey(ctx.products, 'sku', skuText);
    var unit = String(ln.price === undefined || ln.price === null ? '' : ln.price).trim() === '' ? prod.pricePence : toPence(String(ln.price));
    var qty = parseQty(ln.qty).value;
    var a = lineAmounts(qty, unit, prod.vatRate, chargeVat);
    var rate = chargeVat ? prod.vatRate : 0;
    lines.push({ sku: prod.sku, description: prod.name, qty: qty, unitPence: unit, ratePct: rate, net: a.net, vat: a.vat, gross: a.gross });
    totals.net += a.net; totals.vat += a.vat; totals.gross += a.gross;
    var k = String(rate);
    byRate[k] = byRate[k] || { ratePct: rate, net: 0, vat: 0 };
    byRate[k].net += a.net; byRate[k].vat += a.vat;
  });
  var rates = Object.keys(byRate).map(function (k) { return byRate[k]; }).sort(function (a, b) { return b.ratePct - a.ratePct; });
  return {
    number: number,
    docType: docType,
    issueDate: issue,
    dueDate: dueDate(issue, client.terms),
    terms: client.terms,
    client: { id: client.id, name: client.name, email: client.email || '', country: client.country },
    lines: lines,
    totals: totals,
    vatSummary: rates
  };
}

/* ---------- Invoice page (used for the preview and for the PDF) ---------- */

function escapeHtml(s) {
  return String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
  });
}

var COMPANY = {
  name: 'Linden and Moss Supplies',
  address: ['Unit 4, Quarry Yard', 'Sampleton, SA1 2AB'],
  vatNo: 'VAT no. GB 000 0000 00',
  bank: 'Bank: sort code 00-00-00, account 00000000'
};

function renderInvoiceHtml(inv) {
  var isTax = inv.docType === DOC_TAX;
  var rows = inv.lines.map(function (l) {
    return '<tr><td class="c" data-label="Product code">' + escapeHtml(l.sku) + '</td><td class="d" data-label="Description">' + escapeHtml(l.description) + '</td><td class="n" data-label="Quantity">' + l.qty +
      '</td><td class="n" data-label="Unit price excl. VAT">' + formatMoney(l.unitPence) + '</td>' + (isTax ? '<td class="n" data-label="VAT rate">' + l.ratePct + '%</td>' : '') +
      '<td class="n" data-label="Amount excl. VAT">' + formatMoney(l.net) + '</td></tr>';
  }).join('');
  var vatRows = '<tr><td>VAT</td><td class="n">None charged</td></tr>';
  if (isTax) {
    vatRows = '<tr><td>Total VAT</td><td class="n">' + formatMoney(inv.totals.vat) + '</td></tr>';
  }
  return '<div class="inv"><style>' +
    '.inv{font-family:"Open Sans",Arial,sans-serif;color:#262626;font-size:12.5px;line-height:1.45;padding:20px 16px;background:#fff}' +
    '.inv h2{font-family:"Cormorant Garamond",Georgia,serif;font-size:30px;margin:0 0 2px;color:#007B80}' +
    '.inv .top{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;border-bottom:2px solid #111D36;padding-bottom:12px;margin-bottom:14px}' +
    '.inv table{width:100%;border-collapse:collapse;margin:10px 0}' +
    '.inv th{text-align:left;background:#111D36;color:#fff;font-weight:700;padding:6px 4px;font-size:12px;-webkit-print-color-adjust:exact;print-color-adjust:exact}' +
    '.inv td{padding:6px 4px;border-bottom:1px solid #B7F1EE}' +
    '.inv .n{text-align:right;white-space:nowrap}.inv td{overflow-wrap:anywhere}.inv .tot td:first-child{white-space:normal}' +
    '.inv .tot td{border:0;padding:3px 4px}.inv .grand td{font-weight:700;font-size:15px;border-top:2px solid #111D36}' +
    '.inv .small{font-size:11.5px;color:#262626}' +
    '.inv .c{white-space:nowrap;overflow-wrap:normal}' +
    '@media(max-width:560px){.inv .items thead{display:none}.inv .items,.inv .items tbody{display:block}.inv .items tr{display:block;border:1px solid #B7F1EE;border-radius:6px;margin:8px 0;padding:6px 10px}.inv .items td{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0;text-align:right;overflow-wrap:normal}.inv .items td::before{content:attr(data-label);font-weight:700;text-align:left;white-space:nowrap}.inv .items td.d{overflow-wrap:anywhere}}' +
    '</style>' +
    '<div class="top"><div><h2>' + escapeHtml(inv.docType) + '</h2><div><strong>' + escapeHtml(inv.number) + '</strong></div>' +
    '<div>Date: ' + formatUK(inv.issueDate) + '</div><div>Payment due: ' + formatUK(inv.dueDate) + ' (' + escapeHtml(inv.terms) + ')</div></div>' +
    '<div><strong>' + escapeHtml(COMPANY.name) + '</strong><br>' + COMPANY.address.map(escapeHtml).join('<br>') + '<br>' + escapeHtml(COMPANY.vatNo) + '</div></div>' +
    '<div><strong>Bill to</strong><br>' + escapeHtml(inv.client.name) + '<br><span class="small">Country: ' + escapeHtml(inv.client.country) + '</span></div>' +
    '<div><table class="items"><thead><tr><th>Product code</th><th class="d">Description</th><th class="n">Quantity</th><th class="n">Unit price excl. VAT</th>' + (isTax ? '<th class="n">VAT rate</th>' : '') + '<th class="n">Amount excl. VAT</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
    '<table class="tot" style="width:100%;max-width:440px;margin-left:auto"><tbody><tr><td>Total excl. VAT</td><td class="n">' + formatMoney(inv.totals.net) + '</td></tr>' + vatRows +
    '<tr class="grand"><td>Total incl. VAT</td><td class="n">' + formatMoney(inv.totals.gross) + '</td></tr></tbody></table>' +
    (isTax ? '' : '<p class="small">Export invoice: no VAT charged.</p>') +
    '<p class="small">' + escapeHtml(COMPANY.bank) + '</p></div>';
}

/* ---------- Cash flow ---------- */

/**
 * opts: { today, opening, days (default 13), items: [{ id, kind: 'in'|'out', label, due, amount | amountPence, paid, check }] }
 * Paid items are left out. Items due before today are "overdue" and are listed apart from the running balance.
 * Items due after the last day are counted in "later".
 */
function buildCashflow(opts) {
  var problems = [];
  var today = normaliseDate(opts.today);
  if (!today) return { ok: false, problems: ['Today\'s date is not a real date. Fix: pick a date such as 2026-12-14.'] };
  var open = toPence(typeof opts.opening === 'number' || typeof opts.opening === 'string' ? opts.opening : null);
  if (open === null) return { ok: false, problems: ['The opening balance is not an amount. Fix: type your bank balance like 2400 or 2400.50 (a minus sign is fine if you are overdrawn).'] };
  var n = opts.days || CASHFLOW_DAYS;
  var days = [];
  for (var i = 0; i < n; i++) days.push({ date: addDays(today, i), items: [], inPence: 0, outPence: 0, closingPence: 0 });
  var overdue = [], later = [];
  (opts.items || []).forEach(function (it) {
    if (it.paid) return;
    var due = normaliseDate(it.due);
    var amt = it.amountPence !== undefined ? it.amountPence : toPence(it.amount);
    var name = it.label || it.id || 'An item';
    if (!due) { problems.push(name + ' has no usable due date. Fix: enter a real date. It is left out until then.'); return; }
    if (amt === null || !isFinite(amt) || amt <= 0) { problems.push(name + ' has an amount that is missing or not above zero. Fix: enter the amount. It is left out until then.'); return; }
    var copy = { id: it.id, kind: it.kind, label: it.label, due: due, amountPence: amt, check: !!it.check };
    var d = daysBetween(today, due);
    if (d < 0) overdue.push(copy);
    else if (d >= n) later.push(copy);
    else days[d].items.push(copy);
  });
  var bal = open, lowest = null;
  days.forEach(function (day, idx) {
    day.items.forEach(function (it) { if (it.kind === 'in') day.inPence += it.amountPence; else day.outPence += it.amountPence; });
    bal = bal + day.inPence - day.outPence;
    day.closingPence = bal;
    if (lowest === null || bal < lowest.closingPence) lowest = { index: idx, date: day.date, closingPence: bal };
  });
  var odIn = 0, odOut = 0;
  overdue.forEach(function (it) { if (it.kind === 'in') odIn += it.amountPence; else odOut += it.amountPence; });
  overdue.sort(function (a, b) { return a.due < b.due ? -1 : a.due > b.due ? 1 : 0; });
  return {
    ok: true, today: today, openingPence: open, days: days, overdue: overdue, later: later,
    overdueInPence: odIn, overdueOutPence: odOut, lowest: lowest, endPence: bal,
    goesBelowZero: lowest.closingPence < 0, problems: problems
  };
}

/* ===================== Payments, ageing, VAT summary, sales analysis, month end ===================== */

var PAYMENT_METHODS = ['Bank transfer', 'Card', 'Cheque', 'Cash'];
var PRODUCT_CATEGORIES = ['Boxes', 'Bags', 'Ribbon', 'Paper', 'Labels', 'Craft'];
/* Ageing bands, in days past the due date. Not yet due is listed apart. */
var AGEING_BANDS = [
  { key: 'current', label: 'Not yet due' },
  { key: '0-30', label: '0-30 days' },
  { key: '31-60', label: '31-60 days' },
  { key: '61+', label: '61+ days' }
];

/** Total of the payments recorded against one invoice number, in whole pence. */
function paidPence(number, payments) {
  var t = 0;
  (payments || []).forEach(function (p) { if (p.invoice === number) t += p.amountPence; });
  return t;
}
/** What is still owed on an invoice (total incl. VAT less payments). */
function outstandingPence(inv, payments) { return inv.totals.gross - paidPence(inv.number, payments); }
/** 'Paid', 'Part paid' or 'Unpaid'. */
function paymentStatus(inv, payments) {
  var paid = paidPence(inv.number, payments);
  if (inv.totals.gross - paid <= 0) return 'Paid';
  return paid > 0 ? 'Part paid' : 'Unpaid';
}

/**
 * input: { invoice, date, amount, method }. Returns a list of { line, text }. Empty means fine to record.
 * A partial payment is fine. More than is owed is not.
 */
function checkPayment(input, invoices, payments, today) {
  var errs = [];
  function add(text) { errs.push({ line: 0, text: text }); }
  var inv = findByKey(invoices, 'number', input.invoice);
  var owed = null;
  if (!input.invoice) add('No invoice chosen. Fix: pick the invoice the money is for.');
  else if (!inv) add('That invoice is not in the Sales log. Fix: pick one from the list.');
  else {
    owed = outstandingPence(inv, payments);
    if (owed <= 0) { add(inv.number + ' is already paid in full. Fix: pick another invoice.'); owed = null; }
  }
  var d = normaliseDate(input.date);
  if (!d) add('The payment date is missing or is not a real date. Fix: pick a date such as 2026-12-14.');
  else {
    if (today && daysBetween(today, d) > 0) add('The payment date is in the future. Fix: record a payment on the day the money arrives.');
    if (inv && daysBetween(inv.issueDate, d) < 0) add('The payment date is before the invoice date (' + formatUK(inv.issueDate) + '). Fix: check the date.');
  }
  var amt = toPence(input.amount === undefined ? null : input.amount);
  if (String(input.amount === undefined || input.amount === null ? '' : input.amount).trim() === '') add('The amount is missing. Fix: type the amount received, like 250.00.');
  else if (amt === null) add('The amount "' + input.amount + '" is not an amount. Fix: type it like 250.00.');
  else if (amt <= 0) add('The amount is zero or less. Fix: type the amount received, above zero.');
  else if (owed !== null && amt > owed) add('The amount is more than the ' + formatMoney(owed) + ' still owed on ' + inv.number + '. Fix: type ' + formatMoney(owed) + ' or less.');
  if (PAYMENT_METHODS.indexOf(input.method) < 0) add('No payment method chosen. Fix: pick one from the list.');
  return errs;
}

/** Makes the payment record. Call checkPayment first. */
function buildPayment(input, payments) {
  var max = 0;
  (payments || []).forEach(function (p) { var m = /^P(\d+)$/.exec(p.id); if (m) max = Math.max(max, parseInt(m[1], 10)); });
  return { id: 'P' + pad2(max + 1), invoice: input.invoice, date: normaliseDate(input.date), amountPence: toPence(input.amount), method: input.method };
}

/**
 * Debtor ageing: every invoice with something still owed, sorted into bands by days past its due date.
 * Returns { rows: [{ number, client, due, daysLate, owedPence, band }], bands: { key: { count, pence } }, totalPence }.
 */
function buildAgeing(invoices, payments, today) {
  var rows = [], bands = {}, total = 0;
  AGEING_BANDS.forEach(function (b) { bands[b.key] = { count: 0, pence: 0 }; });
  invoices.forEach(function (inv) {
    var owed = outstandingPence(inv, payments);
    if (owed <= 0) return;
    var late = daysBetween(inv.dueDate, today);
    var band = late < 0 ? 'current' : late <= 30 ? '0-30' : late <= 60 ? '31-60' : '61+';
    rows.push({ number: inv.number, client: inv.client.name, clientId: inv.client.id, due: inv.dueDate, daysLate: late, owedPence: owed, band: band });
    bands[band].count++; bands[band].pence += owed; total += owed;
  });
  rows.sort(function (a, b) { return b.daysLate - a.daysLate; });
  return { rows: rows, bands: bands, totalPence: total };
}

/** 'YYYY-MM' of an ISO date. */
function monthOf(iso) { return String(iso).slice(0, 7); }

/**
 * VAT summary for the invoices ISSUED in one month ('YYYY-MM'): VAT on sales by rate.
 * Sales to overseas clients carry no VAT and are shown on their own line.
 */
function buildVatSummary(invoices, month) {
  var byRate = {}, overseasNet = 0, count = 0, net = 0, vat = 0;
  invoices.forEach(function (inv) {
    if (monthOf(inv.issueDate) !== month) return;
    count++;
    inv.lines.forEach(function (l) {
      net += l.net; vat += l.vat;
      if (inv.docType !== DOC_TAX) { overseasNet += l.net; return; }
      var k = String(l.ratePct);
      byRate[k] = byRate[k] || { ratePct: l.ratePct, net: 0, vat: 0 };
      byRate[k].net += l.net; byRate[k].vat += l.vat;
    });
  });
  var rates = Object.keys(byRate).map(function (k) { return byRate[k]; }).sort(function (a, b) { return b.ratePct - a.ratePct; });
  return { month: month, invoiceCount: count, byRate: rates, overseasNetPence: overseasNet, totalNetPence: net, totalVatPence: vat, totalGrossPence: net + vat };
}

/** Sales (Amount excl. VAT) by client and by product for one month, biggest first. */
function buildSalesBy(invoices, month) {
  var cl = {}, pr = {}, net = 0;
  invoices.forEach(function (inv) {
    if (month && monthOf(inv.issueDate) !== month) return;
    var c = cl[inv.client.id] = cl[inv.client.id] || { id: inv.client.id, name: inv.client.name, invoices: 0, netPence: 0 };
    c.invoices++;
    inv.lines.forEach(function (l) {
      c.netPence += l.net; net += l.net;
      var p = pr[l.sku] = pr[l.sku] || { sku: l.sku, description: l.description, qty: 0, netPence: 0 };
      p.qty += l.qty; p.netPence += l.net;
    });
  });
  function list(o) { return Object.keys(o).map(function (k) { return o[k]; }).sort(function (a, b) {
      if (b.netPence !== a.netPence) return b.netPence - a.netPence;
      var x = a.name || a.sku, y = b.name || b.sku; return x < y ? -1 : x > y ? 1 : 0;
    });
  }
  return { byClient: list(cl), byProduct: list(pr), totalNetPence: net };
}

/**
 * The month-end pack: what goes to the accountant, and whether each part is ready.
 * opts: { month, today, invoices, payments, bills, clients }
 * Returns { rows: [{ item, source, detail, status, note }], ready, total }. status is 'Ready' or 'Check'.
 */
function buildMonthEnd(opts) {
  var m = opts.month, rows = [];
  var inv = opts.invoices.filter(function (i) { return monthOf(i.issueDate) === m; });
  var nums = inv.map(function (i) { return i.number; });
  var np = findNumberProblems(opts.invoices.map(function (i) { return i.number; }));
  rows.push({ item: 'Sales invoices issued', source: 'Sales log', detail: inv.length + (inv.length === 1 ? ' invoice' : ' invoices'),
    status: np.length ? 'Check' : 'Ready', note: np.length ? 'Fix: look at the invoice numbers: ' + np[0] : 'Numbers run without gaps or repeats.' });
  var pay = (opts.payments || []).filter(function (p) { return monthOf(p.date) === m; });
  var payTotal = 0; pay.forEach(function (p) { payTotal += p.amountPence; });
  var orphan = pay.filter(function (p) { return !findByKey(opts.invoices, 'number', p.invoice); });
  rows.push({ item: 'Payments received', source: 'Payments', detail: pay.length + (pay.length === 1 ? ' payment, ' : ' payments, ') + formatMoney(payTotal),
    status: orphan.length ? 'Check' : 'Ready', note: orphan.length ? 'Fix: ' + orphan.length + ' payment(s) have no matching invoice.' : 'Every payment is matched to an invoice.' });
  var vs = buildVatSummary(opts.invoices, m);
  rows.push({ item: 'VAT summary', source: 'Reports', detail: 'VAT on sales ' + formatMoney(vs.totalVatPence), status: 'Ready', note: 'Rates are those in the Product list. Your accountant files the return.' });
  var ag = buildAgeing(opts.invoices, opts.payments, opts.today);
  var old = ag.bands['61+'];
  rows.push({ item: 'Aged receivables', source: 'Reports', detail: ag.rows.length + ' open, ' + formatMoney(ag.totalPence),
    status: old.count ? 'Check' : 'Ready', note: old.count ? 'Fix: decide what to do about ' + old.count + (old.count === 1 ? ' invoice' : ' invoices') + ' over 60 days overdue (' + formatMoney(old.pence) + ').' : 'Nothing is over 60 days overdue.' });
  var bills = (opts.bills || []).filter(function (b) { return monthOf(b.due) === m; });
  var unsure = bills.filter(function (b) { return b.check; });
  rows.push({ item: 'Supplier invoices', source: 'Cash flow', detail: bills.length + (bills.length === 1 ? ' invoice' : ' invoices') + ' due this month',
    status: unsure.length ? 'Check' : 'Ready', note: unsure.length ? 'Fix: confirm ' + unsure.length + (unsure.length === 1 ? ' amount' : ' amounts') + ' marked Check.' : 'No amounts marked Check.' });
  var noCountry = (opts.clients || []).filter(function (c) { return !vatTreatmentFor(c.country); });
  rows.push({ item: 'Client details', source: 'Clients and suppliers', detail: (opts.clients || []).length + ' clients',
    status: noCountry.length ? 'Check' : 'Ready', note: noCountry.length ? 'Fix: set a country for ' + noCountry.map(function (c) { return c.name; }).join(', ') + '.' : 'Every client has a country.' });
  var ready = rows.filter(function (r) { return r.status === 'Ready'; }).length;
  return { month: m, rows: rows, ready: ready, total: rows.length };
}

/** A reminder for an overdue invoice. A draft only: nothing is sent. */
function reminderText(inv, owedPence, today, companyName) {
  var late = daysBetween(inv.dueDate, today);
  var firm = late > 30;
  var subject = (firm ? 'Overdue: ' : 'Reminder: ') + 'invoice ' + inv.number;
  var body = 'Hello,\n\n' +
    (firm ? 'Invoice ' + inv.number + ' for ' + formatMoney(inv.totals.gross) + ' was due on ' + formatUK(inv.dueDate) + ' and is now ' + late + ' days late.'
          : 'A quick reminder that invoice ' + inv.number + ' for ' + formatMoney(inv.totals.gross) + ' was due on ' + formatUK(inv.dueDate) + '.') + '\n' +
    (owedPence < inv.totals.gross ? 'Thank you for the payment already made. The amount still owed is ' + formatMoney(owedPence) + '.' : 'The amount owed is ' + formatMoney(owedPence) + '.') + '\n\n' +
    (firm ? 'Please pay it this week, or tell us when we can expect payment.' : 'If you have already paid, please ignore this note.') + '\n\n' +
    'Thank you,\n' + companyName;
  return { subject: subject, body: body };
}

/* ===================== Price list import and data checks ===================== */

var PRICE_HEADINGS = ['Product code', 'Name', 'Category', 'Size', 'Colour', 'Unit price', 'VAT rate'];
/* Optional extra heading: the file name of the product image, such as BX-KRAFT-M-NAT.jpg. */
var IMAGE_HEADING = 'Image';
var IMAGE_MAX_BYTES = 2 * 1024 * 1024;

/**
 * Checks one image file: { name, type, size } (type is the MIME type, size is bytes).
 * Returns a list of plain messages. An empty list means the file is fine.
 * Only JPEG and PNG are accepted, up to 2 MB.
 */
function checkImageFile(file) {
  var out = [], name = String(file.name || ''), ext = (name.match(/\.([A-Za-z0-9]+)$/) || [])[1];
  ext = ext ? ext.toLowerCase() : '';
  var okExt = ext === 'jpg' || ext === 'jpeg' || ext === 'png';
  var okType = file.type === 'image/jpeg' || file.type === 'image/png';
  if (!okExt || (file.type && !okType)) out.push('The file ' + name + ' is not a JPEG or PNG picture. Fix: save it as .jpg or .png and add it again.');
  else if (file.size > IMAGE_MAX_BYTES) out.push('The file ' + name + ' is ' + (Math.ceil(file.size / 1024 / 1024 * 10) / 10) + ' MB. Fix: make it 2 MB or smaller and add it again.');
  else if (!(file.size > 0)) out.push('The file ' + name + ' is empty. Fix: choose the picture again.');
  return out;
}

/** Splits pasted text (commas or tabs, quotes allowed) into rows of cells. */
function splitDelimited(text) {
  var s = String(text === null || text === undefined ? '' : text).replace(/^﻿/, '').replace(/\r\n?/g, '\n');
  var first = s.split('\n')[0];
  var delim = first.indexOf('\t') >= 0 ? '\t' : ',';
  var rows = [], row = [], cell = '', q = false, i, ch;
  for (i = 0; i < s.length; i++) {
    ch = s.charAt(i);
    if (q) { if (ch === '"') { if (s.charAt(i + 1) === '"') { cell += '"'; i++; } else q = false; } else cell += ch; }
    else if (ch === '"') q = true;
    else if (ch === delim) { row.push(cell); cell = ''; }
    else if (ch === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
    else cell += ch;
  }
  row.push(cell); rows.push(row);
  return rows;
}

var SAFE_TEXT = new RegExp("^[\\p{L}\\p{N} .,'&%+()/\\-]*$", 'u');

/**
 * The data checks for a price list.
 * text: the pasted CSV or tab text, with a heading row. categories: the allowed category names.
 * Returns { rows: [...clean rows], problems: [{ line, text }], ok }. ok is true only when there are no problems.
 * A "line" is the line number in the pasted text (the heading row is line 1).
 */
function checkPriceList(text, categories, files) {
  files = files || [];
  var problems = [];
  function add(line, t, kind) { problems.push({ line: line, text: t, kind: kind || 'format' }); }
  var grid = splitDelimited(text).map(function (r, i) { return { line: i + 1, cells: r }; })
    .filter(function (r) { return r.cells.join('').trim() !== ''; });
  if (!grid.length) return { rows: [], problems: [{ line: 0, text: 'Nothing was pasted. Fix: paste the price list with its heading row, or choose a file.', kind: 'format' }], ok: false };
  var head = grid[0].cells.map(function (c) { return c.trim().toLowerCase().replace(/ %$/, ''); });
  var idx = {};
  PRICE_HEADINGS.forEach(function (h) { idx[h] = head.indexOf(h.toLowerCase()); });
  var missing = PRICE_HEADINGS.filter(function (h) { return idx[h] < 0; });
  if (missing.length) {
    return { rows: [], problems: [{ line: grid[0].line, text: 'The heading row is missing ' + missing.join(', ') + '. Fix: the first line must be: ' + PRICE_HEADINGS.join(', ') + '.', kind: 'format' }], ok: false };
  }
  var imgIdx = head.indexOf(IMAGE_HEADING.toLowerCase());
  var byName = {}, used = {};
  files.forEach(function (f) { byName[String(f.name).toLowerCase()] = f; });
  var rows = [], seen = {};
  grid.slice(1).forEach(function (r) {
    var ln = r.line, g = function (h) { return String(r.cells[idx[h]] === undefined ? '' : r.cells[idx[h]]).trim(); };
    var code = g('Product code'), name = g('Name'), cat = g('Category'), size = g('Size'), colour = g('Colour'), priceText = g('Unit price'), rateText = g('VAT rate');
    var before = problems.length, imageName = imgIdx >= 0 && r.cells[imgIdx] !== undefined ? String(r.cells[imgIdx]).trim() : '';
    if (imageName) {
      var f = byName[imageName.toLowerCase()];
      if (!f) add(ln, 'Line ' + ln + ': the image file ' + imageName + ' was not added. Fix: add it with Add product images, or clear the Image cell.', 'image');
      else { used[imageName.toLowerCase()] = true; checkImageFile(f).forEach(function (m) { add(ln, 'Line ' + ln + ': ' + m, 'image'); }); }
    }
    if (!code) add(ln, 'Line ' + ln + ': the product code is missing. Fix: give every product a code.', 'code');
    else {
      if (!/^[A-Za-z0-9][A-Za-z0-9-]*$/.test(code)) add(ln, 'Line ' + ln + ': the code "' + code + '" has a character we cannot use. Fix: use letters, numbers and hyphens only, with no spaces.', 'characters');
      var key = code.toUpperCase();
      if (seen[key] !== undefined) add(ln, 'Line ' + ln + ': the code ' + code + ' is already on line ' + seen[key] + '. Fix: keep one line for each code.', 'code');
      else seen[key] = ln;
    }
    if (!name) add(ln, 'Line ' + ln + ': the name is missing. Fix: type a name for ' + (code || 'this product') + '.', 'name');
    [['name', name], ['size', size], ['colour', colour]].forEach(function (p) {
      if (p[1] && !SAFE_TEXT.test(p[1])) {
        var bad = p[1].split('').filter(function (c) { return !SAFE_TEXT.test(c); })[0];
        add(ln, 'Line ' + ln + ': the ' + p[0] + ' has a character we cannot use (' + (bad.charCodeAt(0) < 32 ? 'a hidden control character' : '"' + bad + '"') + '). Fix: remove it.', 'characters');
      }
    });
    if (categories.indexOf(cat) < 0) add(ln, 'Line ' + ln + ': the category "' + cat + '" is not one we use. Fix: choose one of ' + categories.join(', ') + '.', 'category');
    var price = toPence(priceText);
    if (priceText === '') add(ln, 'Line ' + ln + ': the unit price is missing. Fix: type the price before VAT, like 4.50.', 'price');
    else if (price === null) add(ln, 'Line ' + ln + ': the unit price "' + priceText + '" is not an amount. Fix: type it like 4.50.', 'price');
    else if (price <= 0) add(ln, 'Line ' + ln + ': the unit price is zero or less. Fix: type the real price, above zero.', 'price');
    var rate = rateText === '' ? null : Number(rateText.replace(/%$/, ''));
    if (rateText === '') add(ln, 'Line ' + ln + ': the VAT rate is missing. Fix: type the rate, like 20, 5 or 0.', 'vat');
    else if (!isFinite(rate) || rate < 0 || rate > 100) add(ln, 'Line ' + ln + ': the VAT rate "' + rateText + '" is not a rate. Fix: type a number from 0 to 100.', 'vat');
    if (problems.length === before) rows.push({ sku: code.toUpperCase(), name: name, category: cat, size: size, colour: colour, pricePence: price, vatRate: rate, image: imageName });
  });
  if (!grid.slice(1).length) add(0, 'The list has a heading row but no products. Fix: add at least one product line.');
  files.forEach(function (f) {
    if (!used[String(f.name).toLowerCase()]) add(0, 'The image ' + f.name + ' matches no row. Fix: put its exact file name in the Image column, or remove it from the added images.', 'image');
  });
  return { rows: rows, problems: problems, ok: problems.length === 0, hasImages: imgIdx >= 0 || files.length > 0 };
}

/** Adds new products and updates the price, name and details of codes already in the list. */
function applyPriceList(products, rows, images) {
  images = images || {};
  var list = products.map(function (p) { return p; }), added = 0, updated = 0;
  rows.forEach(function (r) {
    var at = -1;
    list.forEach(function (p, i) { if (p.sku.toUpperCase() === r.sku) at = i; });
    var rec = { sku: r.sku, name: r.name, pricePence: r.pricePence, vatRate: r.vatRate, category: r.category, size: r.size, colour: r.colour };
    var img = r.image ? images[r.image.toLowerCase()] : null;
    if (img) rec.image = img; else if (at >= 0 && list[at].image) rec.image = list[at].image;
    if (at < 0) { list.push(rec); added++; } else { list[at] = rec; updated++; }
  });
  return { products: list, added: added, updated: updated };
}
