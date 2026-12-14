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

/* UK bank holidays for England and Wales, from the gov.uk bank holidays page (read 12 Dec 2026). Substitute days are included. */
var BANK_HOLIDAYS = ['2026-01-01', '2026-04-03', '2026-04-06', '2026-05-04', '2026-05-25', '2026-08-31', '2026-12-25', '2026-12-28',
  '2027-01-01', '2027-03-26', '2027-03-29', '2027-05-03', '2027-05-31', '2027-08-30', '2027-12-27', '2027-12-28'];
function isWorkingDay(iso) {
  var dow = new Date(dayNumber(iso) * 86400000).getUTCDay();
  return dow !== 0 && dow !== 6 && BANK_HOLIDAYS.indexOf(iso) < 0;
}
/** Banks do not move money on a weekend or a UK bank holiday. Anything due then settles on the next working day. */
function settleDate(iso, kind, today) {
  var r = iso;
  if (today && iso < today) return iso;
  for (var i = 0; i < 10 && !isWorkingDay(r); i++) r = addDays(r, 1);
  return r;
}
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

  if (String(input.taxPoint || '').trim() && !normaliseDate(input.taxPoint)) add(0, 'The tax point is not a real date. Fix: pick a date like 14 Dec 2026, or leave it empty to use the invoice date.');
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
      else if (prod && pp !== prod.pricePence && !String(input.priceReason || '').trim()) add(n, 'Line ' + n + ': the price is not the list price. Fix: say why in "Reason for the price change". The owner has to approve it.');
    } else if (prod && prod.pricePence <= 0) {
      add(n, 'Line ' + n + ': the Product list unit price for ' + prod.sku + ' is zero. Fix: type a unit price here or correct the Product list.');
    }
  });
  if (used === 0) add(0, 'Line 1 is empty: add a product or remove the line');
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
    var qty = parseQty(ln.qty).value, list = prod.pricePence, unit = list, dis = null;
    var priceText = String(ln.price === undefined || ln.price === null ? '' : ln.price).trim();
    if (priceText === '') {
      var rule = bestDiscountRule(ctx.settings, client.id, qty);
      if (rule) { unit = Math.round(list * (100 - rule.pct) / 100); dis = { pct: rule.pct, reason: rule.reason, kind: rule.kind, ruleId: rule.id }; }
    } else {
      unit = toPence(priceText);
      if (unit !== list) dis = { pct: list ? Math.round((list - unit) * 1000 / list) / 10 : 0, reason: String(input.priceReason || '').trim(), kind: 'manual', ruleId: '' };
    }
    var a = lineAmounts(qty, unit, prod.vatRate, chargeVat);
    var rate = chargeVat ? prod.vatRate : 0;
    var ln2 = { sku: prod.sku, description: prod.name, qty: qty, unitPence: dis ? list : unit, ratePct: rate, net: a.net, vat: a.vat, gross: a.gross };
    if (dis) { ln2.listNet = qty * list; ln2.discountPence = qty * list - a.net; ln2.discountPct = dis.pct; ln2.discountReason = dis.reason; ln2.discountKind = dis.kind; ln2.discountRule = dis.ruleId; ln2.chargedUnitPence = unit; }
    lines.push(ln2);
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
    client: { id: client.id, name: client.name, email: client.email || '', country: client.country, address: client.address || '' },
    taxPoint: normaliseDate(input.taxPoint) || issue,
    lines: lines,
    totals: totals,
    vatSummary: rates,
    priceReason: String(input.priceReason || '').trim(),
    cashDiscount: ctx.settings && ctx.settings.cashDiscount && ctx.settings.cashDiscount.pct > 0 ? { pct: ctx.settings.cashDiscount.pct, days: ctx.settings.cashDiscount.days } : null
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

function invStyle_() {
  return '<style>' +
    '.inv{font-family:"Open Sans",Arial,sans-serif;color:#262626;font-size:14px;line-height:1.5;padding:20px 16px;background:#fff}' +
    '.inv h2{font-family:"Cormorant Garamond",Georgia,serif;font-size:30px;margin:0 0 2px;color:#007B80}' +
    '.inv .top{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;border-bottom:2px solid #111D36;padding-bottom:12px;margin-bottom:14px}' +
    '.inv table{width:100%;border-collapse:collapse;margin:10px 0}' +
    '.inv th{text-align:left;background:#111D36;color:#fff;font-weight:700;padding:6px 4px;font-size:14px;-webkit-print-color-adjust:exact;print-color-adjust:exact}' +
    '.inv td{padding:6px 4px;border-bottom:1px solid #B7F1EE}' +
    '.inv .n{text-align:right;white-space:nowrap}.inv td{overflow-wrap:anywhere}.inv .tot td:first-child{white-space:normal}' +
    '.inv .tot td{border:0;padding:3px 4px}.inv .grand td{font-weight:700;font-size:15px;border-top:2px solid #111D36}' +
    '.inv .small{font-size:14px;color:#262626}' +
    '.inv .c{white-space:nowrap;overflow-wrap:normal}.inv .disc td{color:#007B80;font-weight:700}' +
    '@media(max-width:560px){.inv .items thead{display:none}.inv .items,.inv .items tbody{display:block}.inv .items tr{display:block;border:1px solid #B7F1EE;border-radius:6px;margin:8px 0;padding:6px 10px}.inv .items td{display:flex;justify-content:space-between;gap:12px;border:0;padding:3px 0;text-align:right;overflow-wrap:normal}.inv .items td::before{content:attr(data-label);font-weight:700;text-align:left;white-space:nowrap}.inv .items td.d{overflow-wrap:anywhere}.inv .items .disc td.c{display:none}}' +
    '</style>';
}
function renderInvoiceHtml(inv) {
  var isTax = inv.docType === DOC_TAX;
  var cols = isTax ? 6 : 5;
  var rows = inv.lines.map(function (l) {
    var main = '<tr><td class="c" data-label="Product code">' + escapeHtml(l.sku) + '</td><td class="d" data-label="Description">' + escapeHtml(l.description) + '</td><td class="n" data-label="Quantity">' + l.qty +
      '</td><td class="n" data-label="Unit price excl. VAT">' + formatMoney(l.unitPence) + '</td>' + (isTax ? '<td class="n" data-label="VAT rate">' + l.ratePct + '%</td>' : '') +
      '<td class="n" data-label="Amount excl. VAT">' + formatMoney(l.listNet !== undefined ? l.listNet : l.net) + '</td></tr>';
    if (l.discountPence === undefined) return main;
    var word = l.discountPence >= 0 ? 'Discount' : 'Price increase', pct = Math.abs(l.discountPct);
    return main + '<tr class="disc"><td class="c" data-label="Product code"></td><td class="d" colspan="' + (cols - 2) + '" data-label="Discount">' + word + ' ' + pct + '%' + (l.discountReason ? ': ' + escapeHtml(l.discountReason) : '') + '</td>' +
      '<td class="n" data-label="Amount excl. VAT">' + (l.discountPence >= 0 ? '-' : '') + formatMoney(Math.abs(l.discountPence)) + '</td></tr>';
  }).join('');
  var vatRows = '<tr><td>VAT</td><td class="n">None charged</td></tr>';
  if (isTax) {
    vatRows = '<tr><td>Total VAT</td><td class="n">' + formatMoney(inv.totals.vat) + '</td></tr>';
  }
  return '<div class="inv">' + invStyle_() +
    '<div class="top"><div><h2>' + escapeHtml(inv.docType) + '</h2><div><strong>' + escapeHtml(inv.number) + '</strong></div>' +
    '<div>Date of issue: ' + formatUK(inv.issueDate) + '</div><div>Tax point: ' + formatUK(inv.taxPoint || inv.issueDate) + '</div><div>Payment due: ' + formatUK(inv.dueDate) + ' (' + escapeHtml(inv.terms) + ')</div></div>' +
    '<div><strong>' + escapeHtml(COMPANY.name) + '</strong><br>' + COMPANY.address.map(escapeHtml).join('<br>') + '<br>' + escapeHtml(COMPANY.vatNo) + '</div></div>' +
    '<div><strong>Bill to</strong><br>' + escapeHtml(inv.client.name) + (inv.client.address ? '<br>' + String(inv.client.address).split('|').map(escapeHtml).join('<br>') : '') + '<br>' + escapeHtml(inv.client.country) + '</div>' +
    '<div><table class="items"><thead><tr><th>Product code</th><th class="d">Description</th><th class="n">Quantity</th><th class="n">Unit price excl. VAT</th>' + (isTax ? '<th class="n">VAT rate</th>' : '') + '<th class="n">Amount excl. VAT</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
    '<table class="tot" style="width:100%;max-width:440px;margin-left:auto"><tbody><tr><td>Total excl. VAT</td><td class="n">' + formatMoney(inv.totals.net) + '</td></tr>' + vatRows +
    '<tr class="grand"><td>Total incl. VAT</td><td class="n">' + formatMoney(inv.totals.gross) + '</td></tr></tbody></table>' +
    (isTax ? '' : '<p class="small">Export invoice: no VAT charged.</p>') + (inv.cashDiscount ? '<p class="small">Cash discount: ' + inv.cashDiscount.pct + '% off if paid within ' + inv.cashDiscount.days + ' days.</p>' : '') +
    '<p class="small">' + escapeHtml(COMPANY.bank) + '</p></div>';
}

/** The credit note as a document: its number, the original invoice, the reason, and net, VAT and gross. */
function renderCreditNoteHtml(c, inv) {
  var addr = inv && inv.client.address ? String(inv.client.address).split('|').map(escapeHtml).join('<br>') + '<br>' : '';
  return '<div class="inv">' + invStyle_() +
    '<div class="top"><div><h2>Credit note</h2><div><strong>' + escapeHtml(c.id) + '</strong></div><div>Date of issue: ' + formatUK(c.date) + '</div><div>Against invoice: <strong>' + escapeHtml(c.invoice) + '</strong></div></div>' +
    '<div><strong>' + escapeHtml(COMPANY.name) + '</strong><br>' + COMPANY.address.map(escapeHtml).join('<br>') + '<br>' + escapeHtml(COMPANY.vatNo) + '</div></div>' +
    '<div><strong>Credit to</strong><br>' + escapeHtml(inv ? inv.client.name : '') + '<br>' + addr + escapeHtml(inv ? inv.client.country : '') + '</div>' +
    '<p><strong>Reason:</strong> ' + escapeHtml(c.reason || '') + '</p>' +
    '<table class="tot" style="width:100%;max-width:440px;margin-left:auto"><tbody><tr><td>Total credited excl. VAT</td><td class="n">' + formatMoney(c.netPence) + '</td></tr>' +
    '<tr><td>Total VAT credited</td><td class="n">' + formatMoney(c.vatPence) + '</td></tr>' +
    '<tr class="grand"><td>Total credited incl. VAT</td><td class="n">' + formatMoney(c.amountPence) + '</td></tr></tbody></table>' +
    '<p class="small">This credit note reduces the amount owed on ' + escapeHtml(c.invoice) + '.</p></div>';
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
    var due = normaliseDate(it.due); if (due && opts.settle) due = settleDate(due, it.kind, today);
    var amt = it.amountPence !== undefined ? it.amountPence : toPence(it.amount);
    var name = it.label || it.id || 'An item';
    if (!due) { problems.push(name + ' has no usable due date. Fix: enter a real date. It is left out until then.'); return; }
    if (amt === null || !isFinite(amt) || amt <= 0) { problems.push(name + ' has an amount that is missing or not above zero. Fix: enter the amount. It is left out until then.'); return; }
    var copy = { id: it.id, kind: it.kind, label: it.label, due: due, amountPence: amt, check: !!it.check, cat: it.cat, src: it.src };
    var d = daysBetween(today, due);
    if (d < 0 && opts.overdueSuppliers && it.kind === 'out') { copy.overdueBill = true; days[0].items.push(copy); }
    else if (d < 0) overdue.push(copy);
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

/* ---------- 13-week cash flow forecast (weekly columns) ----------
 * The standard UK short-term forecast layout: Receipts, Payments, Net cash flow, Opening and Closing bank balance.
 * Week 1 starts today. Overdue customer invoices are not counted (they are in Aged receivables).
 * Overdue supplier bills are counted in week 1, because they must be paid now. */
var FORECAST_WEEKS = 13;
var DEFAULT_MINIMUM_PENCE = 50000;
function buildWeekly(opts) {
  var today = normaliseDate(opts.today);
  if (!today) return { ok: false, problems: ['Today\'s date is not a real date. Fix: pick a date such as 2026-12-14.'] };
  var open = toPence(typeof opts.opening === 'number' || typeof opts.opening === 'string' ? opts.opening : null);
  if (open === null) return { ok: false, problems: ['The opening balance is not an amount. Fix: type your bank balance like 2400 or 2400.50 (a minus sign is fine if you are overdrawn).'] };
  var min = opts.minimum === undefined || opts.minimum === '' ? DEFAULT_MINIMUM_PENCE : toPence(typeof opts.minimum === 'number' || typeof opts.minimum === 'string' ? opts.minimum : null);
  if (min === null || min < 0) return { ok: false, problems: ['The minimum cash balance is not an amount. Fix: type an amount like 500 or 500.00.'] };
  var n = opts.weeks || FORECAST_WEEKS, weeks = [], i, problems = [];
  for (i = 0; i < n; i++) weeks.push({ index: i, start: addDays(today, i * 7), end: addDays(today, i * 7 + 6),
    customers: 0, otherIn: 0, receipts: 0, suppliers: 0, overdueOut: 0, vat: 0, otherOut: 0, payments: 0, net: 0, opening: 0, closing: 0, checks: 0 });
  var overdueInPence = 0, overdueIn = 0, later = 0, overdueOutPence = 0, traces = [];
  (opts.items || []).forEach(function (it) {
    if (it.paid) return;
    var due = normaliseDate(it.due), amt = it.amountPence !== undefined ? it.amountPence : toPence(it.amount), name = it.label || it.id || 'An item';
    if (!due) { problems.push(name + ' has no usable due date. Fix: enter a real date. It is left out until then.'); return; }
    if (amt === null || !isFinite(amt) || amt <= 0) { problems.push(name + ' has an amount that is missing or not above zero. Fix: enter the amount. It is left out until then.'); return; }
    if (due && opts.settle) due = settleDate(due, it.kind, today);
    var d = daysBetween(today, due);
    if (d < 0) {
      if (it.kind === 'in') { overdueInPence += amt; overdueIn++; return; }
      weeks[0].overdueOut += amt; overdueOutPence += amt; if (it.check) weeks[0].checks++; traces.push({ week: 0, kind: 'out', cat: 'overdue', label: it.label || it.id, due: due, amountPence: amt, src: it.src || '' }); return;
    }
    var w = Math.floor(d / 7);
    if (w >= n) { later++; return; }
    var wk = weeks[w], cat = it.cat || (it.kind === 'in' ? 'customers' : 'suppliers');
    if (it.kind === 'in') { if (cat === 'other') wk.otherIn += amt; else wk.customers += amt; }
    else if (cat === 'vat') wk.vat += amt; else if (cat === 'other') wk.otherOut += amt; else wk.suppliers += amt;
    if (it.check) wk.checks++;
    traces.push({ week: w, kind: it.kind, cat: cat, label: it.label || it.id, due: due, amountPence: amt, src: it.src || '' });
  });
  var bal = open, totalIn = 0, totalOut = 0, lowest = null, below = null;
  weeks.forEach(function (wk) {
    wk.receipts = wk.customers + wk.otherIn; wk.payments = wk.suppliers + wk.overdueOut + wk.vat + wk.otherOut; wk.net = wk.receipts - wk.payments;
    wk.opening = bal; bal += wk.net; wk.closing = bal; totalIn += wk.receipts; totalOut += wk.payments;
    if (lowest === null || wk.closing < lowest.closing) lowest = wk;
  });
  if (lowest.closing < min) below = { index: lowest.index, end: lowest.end, closingPence: lowest.closing, shortfallPence: min - lowest.closing };
  return { ok: true, today: today, openingPence: open, minimumPence: min, weeks: weeks, totalReceiptsPence: totalIn, totalPaymentsPence: totalOut,
    closingPence: bal, endDate: weeks[n - 1].end, lowest: { index: lowest.index, end: lowest.end, closingPence: lowest.closing }, below: below,
    overdueInPence: overdueInPence, overdueInCount: overdueIn, overdueOutPence: overdueOutPence, later: later, traces: traces, problems: problems };
}
/** Input VAT: VAT on supplier bills dated inside the period (bills carry date and vatPence). */
function inputVatPence(bills, period) {
  var t = 0;
  (bills || []).forEach(function (b) { if (b.date && inPeriod(b.date, period) && b.vatPence) t += b.vatPence; });
  return t;
}
/** The VAT payment for the quarter that contains today: Net VAT due (Output VAT less Input VAT), due one month and seven days after the quarter ends. */
function vatQuarterItem(invoices, today, bills, credits) {
  var t = normaliseDate(today); if (!t) return null;
  var y = +t.slice(0, 4), q = Math.floor((+t.slice(5, 7) - 1) / 3) + 1, r = quarterRange(y, q), out = 0;
  (invoices || []).forEach(function (inv) { if (inv.issueDate >= r.from && inv.issueDate <= r.to) out += inv.totals.vat; });
  var inp = inputVatPence(bills, { from: r.from, to: r.to }), net = out - creditTotals(credits, invoices, { from: r.from, to: r.to }).vatPence - inp;
  if (net <= 0) return null;
  return { id: 'VAT-' + y + 'Q' + q, kind: 'out', cat: 'vat', label: 'Net VAT due for the quarter to ' + formatUK(r.to), due: addDays(r.to, 38), amountPence: net, end: r.to, outputPence: out, inputPence: inp };
}

/* ===================== Payments, ageing, VAT summary, sales analysis, month end ===================== */

var PAYMENT_METHODS = ['Bank transfer', 'Card', 'Cheque', 'Cash'];
var PRODUCT_CATEGORIES = ['Boxes', 'Bags', 'Ribbon', 'Paper', 'Labels', 'Craft'];
/* Ageing bands, in days past the due date. Not yet due is listed apart. */
var AGEING_BANDS = [
  { key: 'current', label: 'Current (not yet due)' },
  { key: '1-30', label: '1-30 days overdue' },
  { key: '31-60', label: '31-60 days overdue' },
  { key: '61-90', label: '61-90 days overdue' },
  { key: '90+', label: '90+ days overdue' }
];

/** Total of the payments recorded against one invoice number, in whole pence. Credit notes still waiting for approval do not count. */
function paidPence(number, payments) {
  var t = 0;
  (payments || []).forEach(function (p) { if (p.invoice === number && !p.pending) t += p.amountPence; });
  return t;
}
/** What is still owed on an invoice (total incl. VAT less payments). */
function outstandingPence(inv, payments) { return inv.totals.gross - paidPence(inv.number, payments); }
function isCreditNote(p) { return p.method === CREDIT_METHOD; }
function isWaiting(x) { return !!(x && !x.void && x.approval && x.approval.status === 'Waiting'); }
/** The owner can send an item back to the clerk with a reason. It stays out of the reports until it is approved. */
function isSentBack(x) { return !!(x && !x.void && x.approval && x.approval.status === 'Sent back'); }
function isHeld(x) { return isWaiting(x) || isSentBack(x); }
/** Returns a copy of the approval, marked Sent back. A reason is required. */
function sendBack(approval, reason, by, date) {
  var why = String(reason || '').trim();
  if (!why) return { ok: false, problems: ['Sending back needs a reason. Fix: say what the clerk should change.'] };
  var a = {}; Object.keys(approval || {}).forEach(function (k) { a[k] = approval[k]; });
  a.status = 'Sent back'; a.reason = why; a.by = by; a.date = date;
  return { ok: true, problems: [], approval: a };
}
/** Invoices that count in the reports: not void and not waiting for approval. */
function reportInvoices(invoices) { return (invoices || []).filter(function (i) { return !i.void && !isHeld(i); }); }
/** Where an invoice is in its life. Void and Waiting for approval come first, then the money, then whether it was sent. */
function invoiceStatus(inv, payments, today) {
  if (inv.void) return inv.void.withdrawn ? 'Withdrawn' : 'Void';
  if (isWaiting(inv)) return 'Waiting for approval';
  if (isSentBack(inv)) return 'Sent back';
  var paid = 0, credit = 0;
  (payments || []).forEach(function (p) { if (p.invoice === inv.number && !p.pending) { if (isCreditNote(p)) credit += p.amountPence; else paid += p.amountPence; } });
  if (inv.totals.gross - paid - credit <= 0) return credit > 0 ? 'Credited' : 'Paid';
  if (today && inv.dueDate < today) return 'Overdue';
  if (paid > 0 || credit > 0) return 'Part paid';
  return inv.sentAt ? 'Sent' : 'Issued';
}
var CREDIT_METHOD = 'Credit note';
/** The life of an invoice, in order. Used by the screens and the README. */
var INVOICE_STATUSES = [
  { name: 'Draft', means: 'Saved but not issued yet. No invoice number.', next: 'Sales (clerk or owner)', buttons: 'Issue invoice, Delete draft', goes: 'Becomes Issued, or Waiting for approval, and gets the next number.' },
  { name: 'Waiting for approval', means: 'Issued by the clerk, and over the approval limit or with a changed price. Not counted in reports yet.', next: 'Owner', buttons: 'Approve, Send back, Void (owner); Withdraw (clerk)', goes: 'Becomes Issued once the owner approves it, Sent back, Void or Withdrawn. The owner and the date are kept.' },
  { name: 'Sent back', means: 'The owner sent it back to the clerk with a reason. It keeps its number and stays out of the reports.', next: 'Sales (clerk)', buttons: 'Edit and resubmit, Withdraw (clerk); Void (owner)', goes: 'Becomes Waiting for approval again when the clerk resubmits it, or Void (owner) or Withdrawn (clerk) if it is not needed.' },
  { name: 'Issued', means: 'Numbered and ready to send. Not sent yet.', next: 'Sales (clerk or owner)', buttons: 'Print or save as PDF, Make Gmail draft, Mark as sent, Void', goes: 'Sent, once someone chooses Mark as sent. A Gmail draft does not count as sent.' },
  { name: 'Sent', means: 'Marked as sent, with the date and who sent it, and inside its payment terms.', next: 'The client pays', buttons: 'Print or save as PDF, Record a payment, Credit note, Void', goes: 'Part paid, Paid, Overdue, Credited or Void.' },
  { name: 'Part paid', means: 'Some money has arrived. Some is still owed.', next: 'Payments (clerk or owner)', buttons: 'Record a payment, Credit note', goes: 'Paid, Overdue or Credited.' },
  { name: 'Overdue', means: 'Past its due date and still owed.', next: 'Payments (clerk or owner)', buttons: 'Send reminder, Log call, Record a payment', goes: 'Paid or Credited. Shown in Aged receivables.' },
  { name: 'Paid', means: 'Everything owed has been received.', next: 'Nobody', buttons: 'None', goes: 'Counted in Payments received in the month-end pack.' },
  { name: 'Credited', means: 'Cancelled in full or part by a credit note. A reason is always kept. Credit notes need the owner to approve them.', next: 'Owner approves', buttons: 'Approve credit note', goes: 'Counted in Credit notes and adjustments in the month-end pack.' },
  { name: 'Withdrawn', means: 'The clerk took back an invoice that had a number but was never approved (waiting or sent back), with a reason. The record and its number are kept, never deleted, so every number is accounted for.', next: 'Sales (clerk or owner), if the work is still needed', buttons: 'Copy to a new invoice', goes: 'Left out of every report. A copy gets the next number.' },
  { name: 'Void', means: 'Cancelled by the owner with a reason, before any payment. The number stays on the Sales log.', next: 'Sales (clerk or owner), if the work is still needed', buttons: 'Copy to a new invoice', goes: 'Left out of every report. A copy is a new draft form that gets the next number.' }
];
var QUOTE_STATUSES = [
  { name: 'Draft', means: 'Being written. The client has not seen it.', buttons: 'Mark as sent, Delete' },
  { name: 'Sent', means: 'Marked as sent, with the date and who sent it. Open until its valid-until date.', buttons: 'Mark accepted, Mark declined' },
  { name: 'Accepted', means: 'The client said yes.', buttons: 'Turn into invoice' },
  { name: 'Declined', means: 'The client said no.', buttons: 'Reopen as draft' },
  { name: 'Expired', means: 'Sent, but past its valid-until date with no answer.', buttons: 'Reopen as draft' }
];
/** Quote status for the screen: a Sent quote past its valid-until date is Expired. */
function quoteStatus(q, today) { return q.status === 'Sent' && today && q.validUntil < today ? 'Expired' : q.status; }
function nextQuoteNumber(quotes, year) {
  var max = 0, pre = 'Q-' + year + '-';
  (quotes || []).forEach(function (q) { if (String(q.id).indexOf(pre) === 0) max = Math.max(max, parseInt(String(q.id).slice(pre.length), 10) || 0); });
  return pre + ('000' + (max + 1)).slice(-4);
}
function nextDraftNumber(drafts) {
  var max = 0; (drafts || []).forEach(function (d) { max = Math.max(max, parseInt(String(d.id).slice(6), 10) || 0); });
  return 'DRAFT-' + ('000' + (max + 1)).slice(-4);
}

/* ---------- Owner settings: approval limit, discount rules, cash discount, expected sales and regular costs ---------- */
var DEFAULT_SETTINGS = {
  approvalThresholdPence: 500000,
  cashDiscount: null,
  discountRules: [
    { id: 'R1', kind: 'trade', label: 'Trade customer', pct: 10, clientIds: ['C02'], reason: 'Trade customer rate' },
    { id: 'R2', kind: 'volume', label: 'Volume break', pct: 5, minQty: 500, reason: 'Volume break, 500 or more' }
  ],
  assumptions: [
    { id: 'A1', kind: 'in', label: 'Expected sales', source: 'Owner estimate', amountPence: 90000, freq: 'weekly', start: '2026-12-21' },
    { id: 'A2', kind: 'out', label: 'Rent', source: 'Lease', amountPence: 85000, freq: 'monthly', start: '2027-01-01' },
    { id: 'A3', kind: 'out', label: 'Wages', source: 'Payroll', amountPence: 135000, freq: 'monthly', start: '2026-12-28' },
    { id: 'A4', kind: 'out', label: 'Insurance', source: 'Standing orders', amountPence: 18000, freq: 'monthly', start: '2027-01-05' }
  ]
};
var ASSUMPTION_FREQS = ['once', 'weekly', 'fortnightly', 'monthly'];
function cloneSettings(x) { return JSON.parse(JSON.stringify(x || DEFAULT_SETTINGS)); }
/** The single best rule for a client and quantity: the largest percentage. Null when none applies. */
function bestDiscountRule(settings, clientId, qty) {
  var best = null;
  ((settings && settings.discountRules) || []).forEach(function (r) {
    var hit = r.kind === 'trade' ? (r.clientIds || []).indexOf(clientId) >= 0 : r.kind === 'volume' ? qty >= r.minQty : false;
    if (hit && r.pct > 0 && (!best || r.pct > best.pct)) best = r;
  });
  return best;
}
/** Why an invoice must wait for the owner. Empty list means it can go straight through. */
function approvalReasons(inv, settings) {
  var why = [], limit = settings && settings.approvalThresholdPence !== undefined ? settings.approvalThresholdPence : 500000;
  if (inv.totals.gross > limit) why.push('Total ' + formatMoney(inv.totals.gross) + ' is over the ' + formatMoney(limit) + ' limit');
  if ((inv.lines || []).some(function (l) { return l.discountKind === 'manual'; })) why.push('Price changed by hand: ' + (inv.priceReason || 'no reason'));
  return why;
}
/** Checks on the Settings form. Returns a list of problems, each ending with a Fix. */
function checkSettings(st) {
  var p = [];
  if (!(st.approvalThresholdPence > 0)) p.push('The approval limit is not an amount above zero. Fix: type an amount like 5000.');
  if (st.cashDiscount && !(st.cashDiscount.pct > 0 && st.cashDiscount.pct < 100 && st.cashDiscount.days > 0)) p.push('The cash discount needs a percentage between 0 and 100 and a number of days. Fix: fill both, or clear both for no cash discount.');
  (st.discountRules || []).forEach(function (r) {
    if (!(r.pct > 0 && r.pct < 100)) p.push(r.label + ': the percentage is not between 0 and 100. Fix: type a number such as 10.');
    if (!String(r.reason || '').trim()) p.push(r.label + ': the reason is empty. Fix: say why the discount is given. It prints on the invoice.');
    if (r.kind === 'volume' && !(r.minQty > 0)) p.push(r.label + ': the quantity is missing. Fix: type the quantity where the break starts.');
  });
  (st.assumptions || []).forEach(function (a) {
    if (!String(a.label || '').trim()) p.push('A forecast line has no name. Fix: name it, for example Rent.');
    if (!(a.amountPence > 0)) p.push((a.label || 'A forecast line') + ': the amount is not above zero. Fix: type an amount like 850.');
    if (!normaliseDate(a.start)) p.push((a.label || 'A forecast line') + ': the first date is not a real date. Fix: pick a date.');
    if (ASSUMPTION_FREQS.indexOf(a.freq) < 0) p.push((a.label || 'A forecast line') + ': pick how often it happens.');
  });
  return p;
}
/** Turns the owner's expected sales and regular costs into dated forecast items, for the weeks from today. */
function expandAssumptions(list, today, weeks) {
  var out = [], t = normaliseDate(today), end = addDays(t, (weeks || FORECAST_WEEKS) * 7 - 1);
  (list || []).forEach(function (a) {
    var d = normaliseDate(a.start); if (!d || !(a.amountPence > 0)) return;
    var n = 0, startDay = +d.slice(8, 10);
    while (d <= end && n < 200) {
      if (d >= t) out.push({ id: a.id + '-' + d, kind: a.kind, cat: 'other', label: a.label, due: d, amountPence: a.amountPence, src: 'Setting: ' + a.label + ' (' + a.source + ')' });
      n++;
      if (a.freq === 'once') break;
      if (a.freq === 'weekly') d = addDays(d, 7);
      else if (a.freq === 'fortnightly') d = addDays(d, 14);
      else { var y = +d.slice(0, 4), m = +d.slice(5, 7) + 1; if (m > 12) { m = 1; y++; } var last = +monthRange(y, m).to.slice(8, 10); d = y + '-' + ('0' + m).slice(-2) + '-' + ('0' + Math.min(startDay, last)).slice(-2); }
    }
  });
  return out;
}
/** Void: owner only, a reason, and only before any money or credit has been applied. */
function voidInvoice(inv, payments, reason, by, date) {
  var why = String(reason || '').trim();
  if (inv.void) return { ok: false, problems: [inv.number + ' is already void.'] };
  if (!why) return { ok: false, problems: ['The reason is empty. Fix: say why the invoice is being voided.'] };
  if (paidPence(inv.number, payments) > 0) return { ok: false, problems: [inv.number + ' has payments or credit on it. Fix: make a credit note instead.'] };
  return { ok: true, problems: [], void: { reason: why, by: by, date: date } };
}
/** A credit note is the only way to reduce an invoice after it was issued. It needs a reason. */
function makeCreditNote(opts) {
  var inv = findByKey(opts.invoices, 'number', opts.invoice), problems = [], reason = String(opts.reason || '').trim();
  var amt = toPence(opts.amount);
  if (!inv) problems.push('That invoice is not on the Sales log. Fix: pick an invoice from the list.');
  else if (inv.void) return { ok: false, problems: [inv.number + ' is void. Fix: pick another invoice.'] };
  var owed = inv ? outstandingPence(inv, opts.payments) : 0;
  if (amt === null || amt <= 0) problems.push('The credit amount is not an amount above zero. Fix: type like 12.50.');
  else if (inv && amt > owed) problems.push('The credit is more than the ' + formatMoney(owed) + ' still owed. Fix: type ' + formatMoney(owed) + ' or less.');
  if (!reason) problems.push('The reason is empty. Fix: say why the invoice is being credited.');
  if (problems.length) return { ok: false, problems: problems };
  var n = 1; (opts.payments || []).forEach(function (p) { if (isCreditNote(p)) n++; });
  var year = inv.issueDate.slice(0, 4), id = 'CN-' + year + '-' + ('000' + n).slice(-4);
  var vatPart = inv.totals.gross ? Math.round(amt * inv.totals.vat / inv.totals.gross) : 0;
  return { ok: true, problems: [], credit: { id: id, invoice: inv.number, date: opts.date, amountPence: amt, netPence: amt - vatPart, vatPence: vatPart, method: CREDIT_METHOD, reason: reason, by: opts.by || '', pending: !opts.approved,
    approval: opts.approved ? { status: 'Approved', by: opts.by || '', date: opts.date } : { status: 'Waiting', by: '', date: '' } } };
}
/** Month-end lock. reviews is { '2026-11': { by, date, note } }. */
function lockProblem(reviews, iso) {
  var m = monthOf(iso), r = reviews && reviews[m];
  return r ? 'The month-end pack for that month was reviewed on ' + formatUK(r.date) + ' and is locked. Fix: use a credit note or an adjustment with a reason, or pick a date in an open month.' : '';
}
/** The first day a month's pack can be reviewed: its last day. */
function reviewFrom(month) { return monthRange(+month.slice(0, 4), +month.slice(5, 7)).to; }
function reviewPack(opts) {
  var m = opts.month, reviews = opts.reviews || {};
  if (reviews[m]) return { ok: false, problems: ['This pack was already reviewed on ' + formatUK(reviews[m].date) + '.'], reviews: reviews };
  var early = opts.today < reviewFrom(m);
  if (early && !opts.early) return { ok: false, problems: ['You can review this pack from ' + formatUK(reviewFrom(m)) + '. Fix: wait until then, or close the month early with a reason.'], reviews: reviews };
  if (early && !String(opts.note || '').trim()) return { ok: false, problems: ['Closing the month early needs a reason. Fix: say why the month is closing before ' + formatUK(reviewFrom(m)) + '.'], reviews: reviews };
  var todo = opts.me.total - opts.me.ready, note = String(opts.note || '').trim();
  if (todo > 0 && !note) return { ok: false, problems: [todo + (todo === 1 ? ' item still needs' : ' items still need') + ' a fix. Fix: write why it is fine to go ahead.'], reviews: reviews };
  var out = {}; Object.keys(reviews).forEach(function (k) { out[k] = reviews[k]; });
  out[m] = { by: opts.by, date: opts.today, note: note, open: todo, early: early, snapshot: opts.me };
  return { ok: true, problems: [], reviews: out };
}
function makeAdjustment(opts) {
  var problems = [], amt = toPence(opts.amount), reason = String(opts.reason || '').trim();
  if (amt === null || amt === 0) problems.push('The adjustment amount is not an amount. Fix: type like 25.00 or -25.00.');
  if (!reason) problems.push('The reason is empty. Fix: say why the pack is being adjusted.');
  if (problems.length) return { ok: false, problems: problems };
  return { ok: true, problems: [], adjustment: { month: opts.month, amountPence: amt, reason: reason, by: opts.by || '', date: opts.date } };
}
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
  // "As at" a date: only invoices issued by then, and only payments received by then, count.
  invoices = invoices.filter(function (i) { return i.issueDate <= today; });
  payments = (payments || []).filter(function (p) { return !p.date || p.date <= today; });
  AGEING_BANDS.forEach(function (b) { bands[b.key] = { count: 0, pence: 0 }; });
  invoices.forEach(function (inv) {
    var owed = outstandingPence(inv, payments);
    if (owed <= 0) return;
    var late = daysBetween(inv.dueDate, today);
    var band = late <= 0 ? 'current' : late <= 30 ? '1-30' : late <= 60 ? '31-60' : late <= 90 ? '61-90' : '90+';
    rows.push({ number: inv.number, client: inv.client.name, clientId: inv.client.id, due: inv.dueDate, daysLate: late, owedPence: owed, band: band });
    bands[band].count++; bands[band].pence += owed; total += owed;
  });
  rows.sort(function (a, b) { return b.daysLate - a.daysLate; });
  return { rows: rows, bands: bands, totalPence: total };
}

/** 'YYYY-MM' of an ISO date. */
function monthOf(iso) { return String(iso).slice(0, 7); }

/* ---------- Report periods ---------- */
var PERIOD_KINDS = [
  { id: 'thisMonth', label: 'This month' }, { id: 'lastMonth', label: 'Last month' },
  { id: 'thisQuarter', label: 'This quarter' }, { id: 'lastQuarter', label: 'Last quarter' },
  { id: 'thisYear', label: 'This year' }, { id: 'custom', label: 'Custom' }
];
var MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
function lastDayOfMonth(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }
function monthRange(y, m) { return { from: y + '-' + pad2(m) + '-01', to: y + '-' + pad2(m) + '-' + pad2(lastDayOfMonth(y, m)) }; }
/** A quarter (calendar quarters: Jan to Mar, Apr to Jun, Jul to Sep, Oct to Dec). q is 1 to 4. */
function quarterRange(y, q) { return { from: y + '-' + pad2(q * 3 - 2) + '-01', to: monthRange(y, q * 3).to }; }
function quarterLabel(y, q) { return 'Q' + q + ' ' + y + ' (' + MONTH_NAMES[q * 3 - 3].slice(0, 3) + ' to ' + MONTH_NAMES[q * 3 - 1].slice(0, 3) + ' ' + y + ')'; }
function periodName(from, to) { return formatUK(from) + ' to ' + formatUK(to); }
/**
 * A report period from a kind and today's date. Custom needs from and to.
 * Returns { ok, from, to, label, problems }. The label is what the summary line says.
 */
function periodRange(kind, today, from, to) {
  var y = +today.slice(0, 4), m = +today.slice(5, 7), q = Math.floor((m - 1) / 3) + 1, r, label;
  if (kind === 'thisMonth') { r = monthRange(y, m); label = MONTH_NAMES[m - 1] + ' ' + y; }
  else if (kind === 'lastMonth') { var ly = m === 1 ? y - 1 : y, lm = m === 1 ? 12 : m - 1; r = monthRange(ly, lm); label = MONTH_NAMES[lm - 1] + ' ' + ly; }
  else if (kind === 'thisQuarter') { r = quarterRange(y, q); label = quarterLabel(y, q); }
  else if (kind === 'lastQuarter') { var qy = q === 1 ? y - 1 : y, qq = q === 1 ? 4 : q - 1; r = quarterRange(qy, qq); label = quarterLabel(qy, qq); }
  else if (kind === 'thisYear') { r = { from: y + '-01-01', to: y + '-12-31' }; label = 'the year ' + y; }
  else if (kind === 'custom') {
    var f = normaliseDate(from), t = normaliseDate(to), problems = [];
    if (!f) problems.push('The From date is not a real date. Fix: pick a date like 1 Oct 2026.');
    if (!t) problems.push('The To date is not a real date. Fix: pick a date like 31 Dec 2026.');
    if (f && t && f > t) problems.push('From is after To. Fix: pick a From date on or before the To date.');
    if (problems.length) return { ok: false, problems: problems };
    r = { from: f, to: t }; label = periodName(f, t);
  } else return { ok: false, problems: ['That period is not one of the choices. Fix: pick one from the list.'] };
  return { ok: true, problems: [], from: r.from, to: r.to, label: label };
}
/** Calendar quarters for the VAT return picker: the current one and the three before it, newest first. */
function vatQuarters(today) {
  var y = +today.slice(0, 4), q = Math.floor((+today.slice(5, 7) - 1) / 3) + 1, out = [];
  for (var i = 0; i < 4; i++) {
    var r = quarterRange(y, q);
    out.push({ id: y + '-Q' + q, from: r.from, to: r.to, label: quarterLabel(y, q) });
    q--; if (q === 0) { q = 4; y--; }
  }
  return out;
}
/** True when iso falls in the period. A period is 'YYYY-MM' or { from, to }. */
function inPeriod(iso, period) {
  if (!period) return true;
  if (typeof period === 'string') return monthOf(iso) === period;
  return iso >= period.from && iso <= period.to;
}

/**
 * VAT summary for the invoices ISSUED in one month ('YYYY-MM'): VAT on sales by rate.
 * Sales to overseas clients carry no VAT and are shown on their own line.
 */
/** Approved credit notes dated inside a period: their net and VAT, and the part that belongs to export invoices. */
function creditTotals(credits, invoices, period) {
  var t = { count: 0, netPence: 0, vatPence: 0, overseasNetPence: 0 };
  (credits || []).forEach(function (c) {
    if (!isCreditNote(c) || c.pending || !inPeriod(c.date, period)) return;
    var inv = findByKey(invoices || [], 'number', c.invoice), net = c.netPence !== undefined ? c.netPence : c.amountPence - (c.vatPence || 0);
    t.count++; t.netPence += net; t.vatPence += c.vatPence || 0;
    if (inv && inv.docType !== DOC_TAX) t.overseasNetPence += net;
  });
  return t;
}
function buildVatSummary(invoices, month, bills, credits) {
  var byRate = {}, overseasNet = 0, count = 0, net = 0, vat = 0;
  invoices.forEach(function (inv) {
    if (!inPeriod(inv.issueDate, month)) return;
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
  var inp = inputVatPence(bills, month), ct = creditTotals(credits, invoices, month);
  net -= ct.netPence; vat -= ct.vatPence; overseasNet -= ct.overseasNetPence;
  return { month: month, invoiceCount: count, byRate: rates, overseasNetPence: overseasNet, totalNetPence: net, totalVatPence: vat, totalGrossPence: net + vat,
    creditCount: ct.count, creditNetPence: ct.netPence, creditVatPence: ct.vatPence,
    outputVatPence: vat, inputVatPence: inp, netVatDuePence: vat - inp };
}

/** Sales (Amount excl. VAT) by client and by product for one month, biggest first. */
function buildSalesBy(invoices, month, credits) {
  var cl = {}, pr = {}, net = 0;
  invoices.forEach(function (inv) {
    if (month && !inPeriod(inv.issueDate, month)) return;
    var c = cl[inv.client.id] = cl[inv.client.id] || { id: inv.client.id, name: inv.client.name, invoices: 0, netPence: 0 };
    c.invoices++;
    inv.lines.forEach(function (l) {
      c.netPence += l.net; net += l.net;
      var p = pr[l.sku] = pr[l.sku] || { sku: l.sku, description: l.description, qty: 0, netPence: 0 };
      p.qty += l.qty; p.netPence += l.net;
    });
  });
  (credits || []).forEach(function (cr) {
    if (!isCreditNote(cr) || cr.pending || (month && !inPeriod(cr.date, month))) return;
    var inv = findByKey(invoices || [], 'number', cr.invoice); if (!inv) return;
    var n = cr.netPence !== undefined ? cr.netPence : cr.amountPence - (cr.vatPence || 0), c = cl[inv.client.id];
    if (c) c.netPence -= n; net -= n;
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
 * Returns { rows: [{ item, source, detail, status, note }], ready, total }. status is 'Ready' or 'Needs a fix'.
 */
function monthWord_(m) { return MONTH_NAMES[+m.slice(5, 7) - 1]; }
function buildMonthEnd(opts) {
  var m = opts.month, rows = [];
  var inv = opts.invoices.filter(function (i) { return monthOf(i.issueDate) === m; });
  var nums = inv.map(function (i) { return i.number; });
  var np = findNumberProblems((opts.numbered || opts.invoices).map(function (i) { return i.number; }));
  rows.push({ item: 'Sales invoices issued', source: 'Sales log', detail: inv.length + (inv.length === 1 ? ' invoice' : ' invoices'),
    status: np.length ? 'Needs a fix' : 'Ready', note: np.length ? 'Fix: look at the invoice numbers: ' + np[0] : 'Numbers run without gaps or repeats.' });
  var pay = (opts.payments || []).filter(function (p) { return monthOf(p.date) === m && !isCreditNote(p) && !p.pending; });
  var payTotal = 0; pay.forEach(function (p) { payTotal += p.amountPence; });
  var orphan = pay.filter(function (p) { return !findByKey(opts.invoices, 'number', p.invoice); });
  rows.push({ item: 'Payments received', source: 'Payments', detail: pay.length + (pay.length === 1 ? ' payment, ' : ' payments, ') + formatMoney(payTotal),
    status: orphan.length ? 'Needs a fix' : 'Ready', note: orphan.length ? 'Fix: ' + orphan.length + ' payment(s) have no matching invoice.' : 'Every payment is matched to an invoice.' });
  var vs = buildVatSummary(opts.invoices, m, opts.bills, opts.payments);
  rows.push({ item: 'VAT summary', source: 'Reports', detail: monthWord_(m) + ' only: Output VAT ' + formatMoney(vs.outputVatPence) + ', Input VAT ' + formatMoney(vs.inputVatPence) + ', Net VAT ' + formatMoney(vs.netVatDuePence), status: 'Ready', note: 'These are the figures for ' + monthWord_(m) + ' alone. The VAT return covers the whole quarter, see the VAT summary tab. Rates are those in the Product list.' });
  var ag = buildAgeing(opts.invoices, opts.payments, opts.today);
  var old = { count: ag.bands['61-90'].count + ag.bands['90+'].count, pence: ag.bands['61-90'].pence + ag.bands['90+'].pence };
  rows.push({ item: 'Aged receivables', source: 'Reports', detail: ag.rows.length + ' open, ' + formatMoney(ag.totalPence),
    status: old.count ? 'Needs a fix' : 'Ready', note: old.count ? 'Fix: decide what to do about ' + old.count + (old.count === 1 ? ' invoice' : ' invoices') + ' over 60 days overdue (' + formatMoney(old.pence) + ').' : 'Nothing is over 60 days overdue.' });
  var bills = (opts.bills || []).filter(function (b) { return monthOf(b.due) === m; });
  var unsure = bills.filter(function (b) { return b.check; });
  rows.push({ item: 'Supplier invoices', source: 'Cash flow', detail: bills.length + (bills.length === 1 ? ' invoice' : ' invoices') + ' due this month',
    status: unsure.length ? 'Needs a fix' : 'Ready', note: unsure.length ? 'Fix: confirm ' + unsure.length + (unsure.length === 1 ? ' amount' : ' amounts') + ' marked Check.' : 'No amounts marked Check.' });
  var noCountry = (opts.clients || []).filter(function (c) { return !vatTreatmentFor(c.country); });
  rows.push({ item: 'Client details', source: 'Clients and suppliers', detail: (opts.clients || []).length + ' clients',
    status: noCountry.length ? 'Needs a fix' : 'Ready', note: noCountry.length ? 'Fix: set a country for ' + noCountry.map(function (c) { return c.name; }).join(', ') + '.' : 'Every client has a country.' });
  var cns = (opts.payments || []).filter(function (p) { return monthOf(p.date) === m && isCreditNote(p) && !p.pending; }), adj = (opts.adjustments || []).filter(function (a) { return a.month === m; });
  var cnTotal = 0; cns.forEach(function (p) { cnTotal += p.amountPence; });
  var adjTotal = 0; adj.forEach(function (a) { adjTotal += a.amountPence; });
  var noReason = cns.concat(adj).filter(function (x) { return !String(x.reason || '').trim(); });
  rows.push({ item: 'Credit notes and adjustments', source: 'Sales log, Month-end pack', detail: cns.length + (cns.length === 1 ? ' credit note, ' : ' credit notes, ') + formatMoney(cnTotal) + '; ' + adj.length + (adj.length === 1 ? ' adjustment, ' : ' adjustments, ') + formatMoney(adjTotal),
    status: noReason.length ? 'Needs a fix' : 'Ready', note: noReason.length ? 'Fix: add a reason to ' + noReason.length + ' item(s).' : (cns.length + adj.length ? 'Each one has a reason.' : 'None this month.') });
  var heldInv = (opts.numbered || opts.invoices).filter(function (i) { return isHeld(i) && !i.void && monthOf(i.issueDate) === m; });
  var heldCn = (opts.payments || []).filter(function (p) { return isCreditNote(p) && p.pending && monthOf(p.date) === m; });
  var nHeld = heldInv.length + heldCn.length;
  rows.push({ item: 'Waiting for approval', source: 'Sales log', detail: nHeld + (nHeld === 1 ? ' item' : ' items'),
    status: nHeld ? 'Needs a fix' : 'Ready', note: nHeld ? 'Fix: the owner approves, sends back or voids ' + (nHeld === 1 ? 'it' : 'them') + ', or the clerk withdraws ' + (nHeld === 1 ? 'it' : 'them') + '. Until then ' + (nHeld === 1 ? 'it is' : 'they are') + ' left out of this pack.' : 'Nothing is waiting.' });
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

/* ---------- Roles and access ----------
 * Three roles. The same rules are used by the page (to show the right tabs) and by Code.gs
 * (to refuse a call from someone who should not make it). The page is never trusted on its own.
 */
var NO_ACCESS = "You don't have access to this. Ask your admin.";
var ALL_TABS = ['issue', 'quotes', 'log', 'product', 'parties', 'record', 'overdue', 'cash', 'day', 'ageing', 'vat', 'salesby', 'pack'];
var ROLE_DEFS = {
  owner: {
    label: 'Owner',
    sees: 'Everything, including Users and access and Settings.',
    does: 'Everything the clerk does, plus approve credit notes and large or changed-price invoices, void invoices, set the rules in Settings, run the reports, review and lock the month-end pack, add adjustments, manage users.',
    tabs: ALL_TABS.concat(['users', 'settings']),
    actions: ['issueInvoice', 'recordPayment', 'editProducts', 'editClients', 'sendReminders', 'editCash', 'markCall', 'viewReports', 'downloadPack', 'emailPack', 'reviewPack', 'adjustPack', 'creditNote', 'manageUsers', 'approve', 'voidInvoice', 'markSent', 'quotes', 'settings']
  },
  clerk: {
    label: 'Accounts clerk',
    sees: 'Sales, Payments, and the product and client lists. No reports.',
    does: 'Write quotes, issue invoices, mark them as sent, record payments, draft reminders, ask for credit notes, update products and clients. Cannot approve, void or change Settings.',
    tabs: ['issue', 'quotes', 'log', 'product', 'parties', 'record', 'overdue'],
    actions: ['issueInvoice', 'recordPayment', 'editProducts', 'editClients', 'sendReminders', 'creditNote', 'markSent', 'quotes']
  },
  accountant: {
    label: 'Accountant',
    sees: 'Reports and the month-end pack. Read only.',
    does: 'Read the reports, download the month-end pack, email it and mark it as reviewed. Cannot issue invoices or record payments.',
    tabs: ['cash', 'day', 'ageing', 'vat', 'salesby', 'pack'],
    actions: ['viewReports', 'downloadPack', 'emailPack', 'reviewPack']
  }
};
function roleIds() { return Object.keys(ROLE_DEFS); }
function roleLabel(id) { return ROLE_DEFS[id] ? ROLE_DEFS[id].label : ''; }
/** A person can hold more than one role. The Users sheet keeps them in one cell, like "clerk, accountant". */
function rolesOf(x) {
  var list = Array.isArray(x) ? x : String(x && x.role !== undefined ? x.role : x || '').split(','), out = [];
  list.forEach(function (r) { r = String(r).trim().toLowerCase(); if (ROLE_DEFS[r] && out.indexOf(r) < 0) out.push(r); });
  return roleIds().filter(function (id) { return out.indexOf(id) >= 0; });
}
function rolesText(x) { return rolesOf(x).join(', '); }
function hasRole(u, id) { return rolesOf(u).indexOf(id) >= 0; }
function rolesLabel(x) { return rolesOf(x).map(roleLabel).join(' and '); }
/** What a person gets is the combined access of all their roles, and nothing else. */
function accessOf(x) {
  var tabs = [], actions = [];
  rolesOf(x).forEach(function (id) {
    ROLE_DEFS[id].tabs.forEach(function (t) { if (tabs.indexOf(t) < 0) tabs.push(t); });
    ROLE_DEFS[id].actions.forEach(function (a) { if (actions.indexOf(a) < 0) actions.push(a); });
  });
  return { tabs: tabs, actions: actions };
}
function findUser(users, email) {
  var e = String(email || '').trim().toLowerCase();
  for (var i = 0; i < users.length; i++) if (String(users[i].email).toLowerCase() === e) return users[i];
  return null;
}
/** One answer for "may this person do this?". action can be an action name or { tab: 'pack' }. */
function authorise(users, email, what) {
  var u = findUser(users, email), def;
  if (!u) return { ok: false, reason: 'unknown', message: NO_ACCESS };
  if (u.status === 'Removed') return { ok: false, reason: 'removed', message: 'This account has been removed. ' + NO_ACCESS.replace("You don't have access to this. ", '') };
  if (u.status !== 'Active') return { ok: false, reason: 'not-active', message: NO_ACCESS };
  def = accessOf(u);
  if (!rolesOf(u).length) return { ok: false, reason: 'no-role', message: NO_ACCESS };
  var allowed = typeof what === 'string' ? def.actions.indexOf(what) >= 0 : def.tabs.indexOf(what.tab) >= 0;
  return allowed ? { ok: true, user: u } : { ok: false, reason: 'not-allowed', message: NO_ACCESS };
}
function ownersLeft(users, exceptEmail) {
  var n = 0, ex = String(exceptEmail || '').toLowerCase();
  users.forEach(function (u) { if (hasRole(u, 'owner') && u.status === 'Active' && String(u.email).toLowerCase() !== ex) n++; });
  return n;
}
/** Checks for the Invite form. Returns a list of problems, each ending with a Fix. */
function checkInvite(users, inv) {
  var p = [], name = String(inv.name || '').trim(), email = String(inv.email || '').trim();
  if (!name) p.push('Name is empty. Fix: type the person\'s name.');
  if (!email) p.push('Email is empty. Fix: type their Google account email.');
  else if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) p.push('"' + email + '" is not an email address. Fix: check the spelling, like name@example.com.');
  else if (findUser(users, email)) p.push(email + ' is already on the list. Fix: change that person\'s role instead.');
  if (!rolesOf(inv.role).length) p.push('No role is chosen. Fix: tick at least one of Owner, Accounts clerk or Accountant.');
  return p;
}
function inviteUser(users, inv, today) {
  var p = checkInvite(users, inv);
  if (p.length) return { ok: false, problems: p, users: users };
  var out = users.slice(); out.push({ name: String(inv.name).trim(), email: String(inv.email).trim(), role: rolesText(inv.role), status: 'Invited', lastActive: '' });
  return { ok: true, problems: [], users: out };
}
function changeRole(users, email, role) {
  var u = findUser(users, email);
  if (!u) return { ok: false, problems: ['That person is not on the list. Fix: refresh the page.'], users: users };
  if (!rolesOf(role).length) return { ok: false, problems: ['No role is chosen. Fix: tick at least one role.'], users: users };
  if (hasRole(u, 'owner') && !hasRole(role, 'owner') && u.status === 'Active' && ownersLeft(users, u.email) === 0) return { ok: false, problems: ['There must be at least one Owner. Fix: make someone else an Owner first.'], users: users };
  return { ok: true, problems: [], users: users.map(function (x) { return x === u ? { name: x.name, email: x.email, role: rolesText(role), status: x.status, lastActive: x.lastActive } : x; }) };
}
function removeUser(users, email) {
  var u = findUser(users, email);
  if (!u) return { ok: false, problems: ['That person is not on the list. Fix: refresh the page.'], users: users };
  if (hasRole(u, 'owner') && u.status === 'Active' && ownersLeft(users, u.email) === 0) return { ok: false, problems: ['There must be at least one Owner. Fix: make someone else an Owner first.'], users: users };
  return { ok: true, problems: [], users: users.map(function (x) { return x === u ? { name: x.name, email: x.email, role: x.role, status: 'Removed', lastActive: x.lastActive } : x; }) };
}
