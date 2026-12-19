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
  var tx = /^(\d{1,2}) ([A-Za-z]{3,9}) (\d{4})$/.exec(s);
  if (tx) { var mi = MONTHS.map(function (m) { return m.toLowerCase(); }).indexOf(tx[2].slice(0, 3).toLowerCase()); if (mi >= 0) return parseISODate(tx[3] + '-' + pad2(mi + 1) + '-' + pad2(+tx[1])); }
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
/* HMRC payments (VAT, PAYE) and wages are paid on the last working day before a weekend or bank holiday. */
function settleBackDate(iso, today) {
  var r = iso;
  if (today && iso < today) return iso;
  for (var i = 0; i < 10 && !isWorkingDay(r); i++) r = addDays(r, -1);
  return today && r < today ? settleDate(iso, 'out', today) : r;
}
function paysBefore_(it) { return it.kind === 'out' && (it.cat === 'vat' || it.hmrc === true || (it.cat === 'other' && /wage|payroll|paye/i.test(String(it.label || '')))); }
/** The Monday on or before a date: UK weeks run Monday to Sunday. */
function weekMonday_(iso) { return addDays(iso, -((new Date(dayNumber(iso) * 86400000).getUTCDay() + 6) % 7)); }
function weekdayOf(iso) { return WEEKDAYS[new Date(dayNumber(iso) * 86400000).getUTCDay()]; }

function formatUK(iso, withWeekday) {
  var p = iso.split('-');
  var core = parseInt(p[2], 10) + ' ' + MONTHS[parseInt(p[1], 10) - 1] + ' ' + p[0];
  return withWeekday ? weekdayOf(iso) + ' ' + core : core;
}

/** A due date never lands on a UK bank holiday: it moves to the next day that is not one. */
function skipBankHoliday(iso) { while (iso && BANK_HOLIDAYS.indexOf(iso) >= 0) iso = addDays(iso, 1); return iso; }
function dueDate(issueIso, termsText) {
  var days = parseTerms(termsText);
  if (days === null || !parseISODate(issueIso)) return null;
  /* the due date is the terms date as it falls; only the cash flow forecast moves a receipt to the next working day */
  return addDays(issueIso, days);
}

/* ---------- Document numbers: PREFIX-YYYY-NNNN, one sequence per type and year ---------- */
var DOC_PREFIX = { quote: 'QUO', order: 'ORD', delivery: 'DN', invoice: 'INV', payment: 'PAY', credit: 'CN' };
function formatDocNumber(prefix, year, seq) {
  var s = String(seq);
  while (s.length < 4) s = '0' + s;
  return prefix + '-' + year + '-' + s;
}
function parseDocNumber(prefix, text) {
  var m = new RegExp('^' + prefix + '-(\\d{4})-(\\d{4,})$').exec(String(text || '').trim());
  return m ? { year: +m[1], seq: parseInt(m[2], 10) } : null;
}
/** The next number for a type and year: one more than the highest number already used, so a number is never reused, even after a cancel. */
function nextDocNumber(prefix, year, existingNumbers) {
  var top = 0;
  (existingNumbers || []).forEach(function (n) { var p = parseDocNumber(prefix, n); if (p && p.year === year && p.seq > top) top = p.seq; });
  return formatDocNumber(prefix, year, top + 1);
}
/** Repeats, bad formats and gaps in a list of numbers of one type. Each year must run 1, 2, 3 with nothing missing. */
function checkDocSequence(prefix, numbers) {
  var out = [], seen = {}, byYear = {};
  (numbers || []).forEach(function (n) {
    var p = parseDocNumber(prefix, n);
    if (!p) { out.push({ type: 'badformat', number: n }); return; }
    if (seen[n]) { out.push({ type: 'repeat', number: n }); return; }
    seen[n] = true; (byYear[p.year] = byYear[p.year] || []).push(p.seq);
  });
  Object.keys(byYear).forEach(function (y) {
    var seqs = byYear[y], top = Math.max.apply(null, seqs);
    for (var i = 1; i <= top; i++) if (seqs.indexOf(i) < 0) out.push({ type: 'gap', number: formatDocNumber(prefix, +y, i) });
  });
  return out;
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
    add(0, 'Select a customer.');
  } else if (!client) {
    add(0, 'Select a customer from your contacts, or add them in Admin first.');
  } else {
    if (!docTypeFor(client.country)) {
      add(0, 'Enter a country for ' + client.name + ' in Admin.');
    }
    if (parseTerms(client.terms) === null) {
      add(0, 'Enter the payment terms for ' + client.name + ' like "30 days" in Admin.');
    }
  }

  var issue = normaliseDate(input.issueDate);
  if (!issue) {
    add(0, 'Enter a real invoice date, such as 14 Dec 2026.');
  } else if (ctx.today) {
    var age = daysBetween(issue, ctx.today);
    if (age < 0) add(0, 'Enter today\'s date or an earlier one as the invoice date.');
    else if (age > 30) add(0, 'Enter an invoice date within the last 30 days.');
  }

  var used = 0;
  var seenSku = {};
  (input.lines || []).forEach(function (ln, i) {
    var n = i + 1;
    var skuText = String(ln.sku === undefined || ln.sku === null ? '' : ln.sku).trim();
    var qtyText = String(ln.qty === undefined || ln.qty === null ? '' : ln.qty).trim();
    if (skuText === '' && qtyText === '') return; // empty row, ignore
    used++;
    var prod = null;
    if (skuText === '') {
      add(n, 'Select a product code on line ' + n + '.');
    } else {
      prod = findByKey(ctx.products, 'sku', skuText);
      if (!prod) add(n, 'Select a product code from the Product list on line ' + n + ' instead of "' + skuText + '", or add it in Admin first.');
      else {
        var key = prod.sku.toLowerCase();
        if (seenSku[key]) add(n, 'Enter ' + prod.sku + ' on one line only (it is on lines ' + seenSku[key] + ' and ' + n + ').');
        else seenSku[key] = n;
        if (typeof prod.vatRate !== 'number' || !isFinite(prod.vatRate) || prod.vatRate < 0) {
          add(n, 'Enter a VAT rate in Admin for ' + prod.sku + ' on line ' + n + '.');
        }
      }
    }
    var q = parseQty(qtyText);
    if (!q.ok) {
      var why = {
        missing: 'Enter the quantity on line ' + n + ', for example 12.',
        notnumber: 'Enter the quantity on line ' + n + ' in digits only, for example 12.',
        notwhole: 'Enter the quantity on line ' + n + ' as a whole number, for example 12.',
        toosmall: 'Enter a quantity of 1 or more on line ' + n + '.',
        toobig: 'Enter a quantity of ' + MAX_QTY + ' or less on line ' + n + '.'
      }[q.reason];
      add(n, why);
    }
    if (prod && !(prod.pricePence > 0)) add(n, 'Enter a price in Admin for ' + prod.sku + ' on line ' + n + '.', 'price');
  });
  if (used === 0) add(0, 'Enter a product on line 1, or remove the line.');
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
  var unit = prod.pricePence;
  if (!(unit > 0)) return null;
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
    var rule = bestDiscountRule(ctx.settings, client.id, Math.max(qty, Number(ln.qualifyQty) || 0));
    if (rule) { dis = { pct: rule.pct, reason: rule.kind === 'volume' && Number(ln.qualifyQty) > qty ? 'Volume discount (order of ' + Number(ln.qualifyQty) + ')' : rule.reason, kind: rule.kind, ruleId: rule.id }; }
    var a = lineAmounts(qty, unit, prod.vatRate, chargeVat);
    if (dis) { var dnet = Math.round(qty * list * (100 - dis.pct) / 100), dvat = chargeVat ? vatPence(dnet, prod.vatRate) : 0; a = { net: dnet, vat: dvat, gross: dnet + dvat }; }
    var rate = chargeVat ? prod.vatRate : 0;
    var ln2 = { sku: prod.sku, description: productName(prod), qty: qty, unitPence: dis ? list : unit, ratePct: rate, net: a.net, vat: a.vat, gross: a.gross };
    if (dis) { ln2.listNet = qty * list; ln2.discountPence = qty * list - a.net; ln2.discountPct = dis.pct; ln2.discountReason = dis.reason; ln2.discountKind = dis.kind; ln2.discountRule = dis.ruleId; }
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
    lines: lines,
    totals: totals,
    vatSummary: rates,
    cashDiscount: ctx.settings && ctx.settings.cashDiscount && ctx.settings.cashDiscount.pct > 0 ? { pct: ctx.settings.cashDiscount.pct, days: ctx.settings.cashDiscount.days } : null
  };
}

/**
 * The owner asked for changes to a draft invoice. The clerk changes the unit prices, the discount, the delivery date and the notes.
 * edits: { prices: [pence per line], discountPct: number, supplyDate: 'YYYY-MM-DD', notes: string }. Returns { ok, problems }.
 */
function reviseInvoice(inv, edits) {
  var problems = [];
  (edits.prices || []).forEach(function (p, i) {
    if (p === null || p === undefined || !(p > 0)) problems.push('Enter the unit price on line ' + (i + 1) + ', like 12.50.');
  });
  var pct = Number(edits.discountPct);
  if (isNaN(pct) || pct < 0 || pct > 100) problems.push('Enter the discount as a percentage from 0 to 100.');
  var sd = edits.supplyDate ? normaliseDate(edits.supplyDate) : '';
  if (edits.supplyDate && !sd) problems.push('Enter the delivery date, such as 14 Dec 2026.');
  if (problems.length) return { ok: false, problems: problems };
  var chargeVat = inv.docType === DOC_TAX, totals = { net: 0, vat: 0, gross: 0 }, byRate = {};
  inv.lines.forEach(function (l, i) {
    var list = edits.prices[i], net = Math.round(l.qty * list * (100 - pct) / 100), vat = chargeVat ? vatPence(net, l.ratePct) : 0;
    l.unitPence = list; l.net = net; l.vat = vat; l.gross = net + vat;
    if (pct > 0) { l.listNet = l.qty * list; l.discountPence = l.qty * list - net; l.discountPct = pct; l.discountReason = l.discountReason || 'Discount agreed with the owner'; }
    else { delete l.listNet; delete l.discountPence; delete l.discountPct; delete l.discountReason; delete l.discountKind; delete l.discountRule; }
    totals.net += net; totals.vat += vat; totals.gross += net + vat;
    var k = String(l.ratePct); byRate[k] = byRate[k] || { ratePct: l.ratePct, net: 0, vat: 0 }; byRate[k].net += net; byRate[k].vat += vat;
  });
  inv.totals = totals;
  inv.vatSummary = Object.keys(byRate).map(function (k) { return byRate[k]; }).sort(function (a, b) { return b.ratePct - a.ratePct; });
  inv.supplyDate = sd || inv.supplyDate; inv.notes = String(edits.notes || '').trim();
  return { ok: true, problems: [] };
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
    '.inv .voidmark{display:inline-block;margin:4px 0;padding:2px 12px;border:2px solid #9B2335;border-radius:4px;color:#9B2335;font-weight:700;font-size:20px;letter-spacing:2px}' +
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
    vatRows = (inv.vatSummary || []).map(function (r) { return '<tr><td>VAT at ' + r.ratePct + '% on ' + formatMoney(r.net) + '</td><td class="n">' + formatMoney(r.vat) + '</td></tr>'; }).join('') + '<tr><td>Total VAT</td><td class="n">' + formatMoney(inv.totals.vat) + '</td></tr>';
  }
  return '<div class="inv">' + invStyle_() +
    '<div class="top"><div><h2>' + escapeHtml(inv.docType) + '</h2>' + (inv.void && !inv.void.withdrawn ? '<div class="voidmark">VOID</div><div>Voided on ' + formatUK(inv.void.date) + '</div>' : '') + '<div><strong>' + escapeHtml(inv.number) + '</strong></div>' +
    '<div>Date of issue: ' + formatUK(inv.issueDate) + '</div>' + (inv.supplyDate ? '<div>Delivery date: ' + formatUK(inv.supplyDate) + '</div>' + (daysBetween(inv.supplyDate, inv.issueDate) > 14 ? '<div>Tax point: ' + formatUK(inv.supplyDate) + '</div>' : '') : '') + '<div>Payment due: ' + formatUK(inv.dueDate) + ' (' + escapeHtml(inv.terms) + ')</div></div>' +
    '<div><strong>' + escapeHtml(COMPANY.name) + '</strong><br>' + COMPANY.address.map(escapeHtml).join('<br>') + '<br>' + escapeHtml(COMPANY.vatNo) + '</div></div>' +
    '<div><strong>Bill to</strong><br>' + escapeHtml(inv.client.name) + (inv.client.address ? '<br>' + String(inv.client.address).split('|').map(escapeHtml).join('<br>') : '') + '<br>' + escapeHtml(inv.client.country) + '</div>' +
    '<div><table class="items"><thead><tr><th>Product code</th><th class="d">Description</th><th class="n">Quantity</th><th class="n">Unit price excl. VAT</th>' + (isTax ? '<th class="n">VAT rate</th>' : '') + '<th class="n">Amount excl. VAT</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
    '<table class="tot" style="width:100%;max-width:440px;margin-left:auto"><tbody><tr><td>Total excl. VAT</td><td class="n">' + formatMoney(inv.totals.net) + '</td></tr>' + vatRows +
    '<tr class="grand"><td>Total incl. VAT</td><td class="n">' + formatMoney(inv.totals.gross) + '</td></tr></tbody></table>' +
    (inv.notes ? '<p class="small">Notes: ' + escapeHtml(inv.notes) + '</p>' : '') + (isTax ? '' : '<p class="small">Export invoice: zero-rated, no VAT charged.</p>') + (inv.cashDiscount ? '<p class="small">Early payment discount: ' + inv.cashDiscount.pct + '% off if paid within ' + inv.cashDiscount.days + ' days.</p>' : '') +
    '<p class="small">' + escapeHtml(COMPANY.bank) + '</p></div>';
}

/** A priced line table shared by the quote document. */
function docPricedRows_(b) {
  return b.lines.map(function (l) {
    var main = '<tr><td class="c" data-label="Product code">' + escapeHtml(l.sku) + '</td><td class="d" data-label="Description">' + escapeHtml(l.description) + '</td><td class="n" data-label="Quantity">' + l.qty +
      '</td><td class="n" data-label="Unit price excl. VAT">' + formatMoney(l.unitPence) + '</td><td class="n" data-label="VAT rate">' + l.ratePct + '%</td><td class="n" data-label="Amount excl. VAT">' + formatMoney(l.listNet !== undefined ? l.listNet : l.net) + '</td></tr>';
    if (l.discountPence === undefined) return main;
    return main + '<tr class="disc"><td class="c" data-label="Product code"></td><td class="d" colspan="4" data-label="Discount">' + (l.discountPence >= 0 ? 'Discount' : 'Price increase') + ' ' + Math.abs(l.discountPct) + '%' + (l.discountReason ? ': ' + escapeHtml(l.discountReason) : '') + '</td><td class="n" data-label="Amount excl. VAT">' + (l.discountPence >= 0 ? '-' : '') + formatMoney(Math.abs(l.discountPence)) + '</td></tr>';
  }).join('');
}
function docAddress_(client) { return escapeHtml(client.name) + (client.address ? '<br>' + String(client.address).split('|').map(escapeHtml).join('<br>') : '') + '<br>' + escapeHtml(client.country); }
function docCompany_() { return '<div><strong>' + escapeHtml(COMPANY.name) + '</strong><br>' + COMPANY.address.map(escapeHtml).join('<br>') + '<br>' + escapeHtml(COMPANY.vatNo) + '</div>'; }
/** The quote as a customer document: number, date, valid until, customer, priced lines with VAT rate, and net, VAT and gross. b comes from buildInvoice. */
function renderQuoteHtml(q, b) {
  var vatRows = (b.vatSummary || []).map(function (r) { return '<tr><td>VAT at ' + r.ratePct + '% on ' + formatMoney(r.net) + '</td><td class="n">' + formatMoney(r.vat) + '</td></tr>'; }).join('');
  return '<div class="inv">' + invStyle_() +
    '<div class="top"><div><h2>Quote</h2><div><strong>' + escapeHtml(/^QUO-/.test(String(q.number)) ? q.number : 'Draft') + '</strong></div><div>Date of quote: ' + formatUK(q.date) + '</div><div>Valid until: ' + formatUK(q.validUntil) + '</div></div>' + docCompany_() + '</div>' +
    '<div><strong>Quote for</strong><br>' + docAddress_(b.client) + '</div>' +
    '<div><table class="items"><thead><tr><th>Product code</th><th class="d">Description</th><th class="n">Quantity</th><th class="n">Unit price excl. VAT</th><th class="n">VAT rate</th><th class="n">Amount excl. VAT</th></tr></thead><tbody>' + docPricedRows_(b) + '</tbody></table></div>' +
    '<table class="tot" style="width:100%;max-width:440px;margin-left:auto"><tbody><tr><td>Total excl. VAT</td><td class="n">' + formatMoney(b.totals.net) + '</td></tr>' + vatRows + '<tr><td>Total VAT</td><td class="n">' + formatMoney(b.totals.vat) + '</td></tr>' +
    '<tr class="grand"><td>Total incl. VAT</td><td class="n">' + formatMoney(b.totals.gross) + '</td></tr></tbody></table></div>';
}
/** The delivery note as a customer document: number, date, order, customer, and the goods with quantities. No prices. */
function renderDeliveryNoteHtml(d, client) {
  var rows = d.lines.map(function (l) { return '<tr><td class="c" data-label="Product code">' + escapeHtml(l.sku) + '</td><td class="d" data-label="Description">' + escapeHtml(l.description) + '</td><td class="n" data-label="Quantity">' + l.qty + '</td></tr>'; }).join('');
  return '<div class="inv">' + invStyle_() +
    '<div class="top"><div><h2>Delivery note</h2><div><strong>' + escapeHtml(/^DN-/.test(String(d.number)) ? d.number : 'Draft') + '</strong></div><div>Date: ' + formatUK(d.date) + '</div>' + (d.order ? '<div>Order: ' + escapeHtml(d.order) + '</div>' : '') +
    (d.deliveredDate ? '<div>Delivered: ' + formatUK(d.deliveredDate) + (d.receivedBy ? ', received by ' + escapeHtml(d.receivedBy) : '') + '</div>' : '') + '</div>' + docCompany_() + '</div>' +
    '<div><strong>Deliver to</strong><br>' + docAddress_(client) + '</div>' +
    '<div><table class="items"><thead><tr><th>Product code</th><th class="d">Description</th><th class="n">Quantity</th></tr></thead><tbody>' + rows + '</tbody></table></div></div>';
}

/** Credit note lines: the credit is spread over the VAT rates of the invoice it credits, one line per rate. */
function creditNoteLines(c, inv) {
  var rates = inv && inv.vatSummary && inv.vatSummary.length ? inv.vatSummary : [{ ratePct: c.netPence ? Math.round((c.vatPence || 0) / c.netPence * 100) : 0, net: c.netPence }];
  var totalNet = rates.reduce(function (t, r) { return t + r.net; }, 0) || c.netPence, left = c.netPence, leftVat = c.vatPence || 0, out = [];
  rates.forEach(function (r, i) {
    var last = i === rates.length - 1, net = last ? left : Math.round(c.netPence * r.net / totalNet), vat = last ? leftVat : Math.round(net * r.ratePct / 100);
    left -= net; leftVat -= vat;
    out.push({ description: 'Credit against ' + c.invoice + (rates.length > 1 ? ' (goods at ' + r.ratePct + '% VAT)' : ''), qty: 1, unitPence: net, ratePct: r.ratePct, netPence: net, vatPence: vat });
  });
  return out;
}

/** The credit note as a UK VAT credit note: number, date, the invoice it credits, the reason, lines with VAT rate, and net, VAT and gross. */
function renderCreditNoteHtml(c, inv) {
  var addr = inv && inv.client.address ? String(inv.client.address).split('|').map(escapeHtml).join('<br>') + '<br>' : '';
  var rows = creditNoteLines(c, inv).map(function (l) {
    return '<tr><td class="d" data-label="Description">' + escapeHtml(l.description) + '</td><td class="n" data-label="Quantity">' + l.qty + '</td><td class="n" data-label="Unit price excl. VAT">' + formatMoney(l.unitPence) +
      '</td><td class="n" data-label="VAT rate">' + l.ratePct + '%</td><td class="n" data-label="VAT">' + formatMoney(l.vatPence) + '</td><td class="n" data-label="Amount excl. VAT">' + formatMoney(l.netPence) + '</td></tr>';
  }).join('');
  return '<div class="inv">' + invStyle_() +
    '<div class="top"><div><h2>Credit note</h2><div><strong>' + escapeHtml(creditNoteLabel(c)) + '</strong></div><div>Date of issue: ' + formatUK(c.date) + '</div><div>Invoice credited: <strong>' + escapeHtml(c.invoice) + '</strong>' + (inv && inv.issueDate ? ' of ' + formatUK(inv.issueDate) : '') + '</div></div>' +
    '<div><strong>' + escapeHtml(COMPANY.name) + '</strong><br>' + COMPANY.address.map(escapeHtml).join('<br>') + '<br>' + escapeHtml(COMPANY.vatNo) + '</div></div>' +
    '<div><strong>Credit to</strong><br>' + escapeHtml(inv ? inv.client.name : '') + '<br>' + addr + escapeHtml(inv ? inv.client.country : '') + '</div>' +
    '<p><strong>Reason:</strong> ' + escapeHtml(c.reason || '') + '</p>' +
    '<div><table class="items"><thead><tr><th class="d">Description</th><th class="n">Quantity</th><th class="n">Unit price excl. VAT</th><th class="n">VAT rate</th><th class="n">VAT</th><th class="n">Amount excl. VAT</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
    '<table class="tot" style="width:100%;max-width:440px;margin-left:auto"><tbody><tr><td>Total credited excl. VAT</td><td class="n">' + formatMoney(c.netPence) + '</td></tr>' +
    '<tr><td>Total VAT credited</td><td class="n">' + formatMoney(c.vatPence) + '</td></tr>' +
    '<tr class="grand"><td>Total credited incl. VAT</td><td class="n">' + formatMoney(c.amountPence) + '</td></tr></tbody></table>' +
    '</div>';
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
  if (!today) return { ok: false, problems: ['Enter a real date for today, such as 14 Dec 2026.'] };
  var open = toPence(typeof opts.opening === 'number' || typeof opts.opening === 'string' ? opts.opening : null);
  if (open === null) return { ok: false, problems: ['Enter your bank balance like 2400 or 2400.50 (a minus sign is fine if you are overdrawn).'] };
  var n = opts.days || CASHFLOW_DAYS;
  var days = [];
  for (var i = 0; i < n; i++) days.push({ date: addDays(today, i), items: [], inPence: 0, outPence: 0, closingPence: 0 });
  var overdue = [], later = [];
  (opts.items || []).forEach(function (it) {
    if (it.paid) return;
    var due = normaliseDate(it.due); if (due && opts.settle) due = paysBefore_(it) ? settleBackDate(due, today) : settleDate(due, it.kind, today);
    var amt = it.amountPence !== undefined ? it.amountPence : toPence(it.amount);
    var name = it.label || it.id || 'An item';
    if (!due) { problems.push('Enter a real due date for ' + name + '.'); return; }
    if (amt === null || !isFinite(amt) || amt <= 0) { problems.push('Enter an amount above zero for ' + name + '.'); return; }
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
 * Week 1 starts today. Overdue customer invoices are not counted (they are in Aged debtors).
 * Overdue supplier bills are counted in week 1, because they must be paid now. */
var FORECAST_WEEKS = 13;
var DEFAULT_MINIMUM_PENCE = 50000;
function buildWeekly(opts) {
  var today = normaliseDate(opts.today);
  if (!today) return { ok: false, problems: ['Enter a real date for today, such as 14 Dec 2026.'] };
  var open = toPence(typeof opts.opening === 'number' || typeof opts.opening === 'string' ? opts.opening : null);
  if (open === null) return { ok: false, problems: ['Enter your bank balance like 2400 or 2400.50 (a minus sign is fine if you are overdrawn).'] };
  var min = opts.minimum === undefined || opts.minimum === '' ? DEFAULT_MINIMUM_PENCE : toPence(typeof opts.minimum === 'number' || typeof opts.minimum === 'string' ? opts.minimum : null);
  if (min === null || min < 0) return { ok: false, problems: ['Enter an amount like 500 or 500.00.'] };
  var n = opts.weeks || FORECAST_WEEKS, weeks = [], i, problems = [];
  for (i = 0; i < n; i++) weeks.push({ index: i, start: addDays(today, i * 7), end: addDays(today, i * 7 + 6),
    customers: 0, otherIn: 0, receipts: 0, suppliers: 0, overdueOut: 0, vat: 0, otherOut: 0, payments: 0, net: 0, opening: 0, closing: 0, checks: 0 });
  var overdueInPence = 0, overdueIn = 0, later = 0, overdueOutPence = 0, traces = [];
  (opts.items || []).forEach(function (it) {
    if (it.paid) return;
    var due = normaliseDate(it.due), amt = it.amountPence !== undefined ? it.amountPence : toPence(it.amount), name = it.label || it.id || 'An item';
    if (!due) { problems.push('Enter a real due date for ' + name + '.'); return; }
    if (amt === null || !isFinite(amt) || amt <= 0) { problems.push('Enter an amount above zero for ' + name + '.'); return; }
    if (due && opts.settle) due = paysBefore_(it) ? settleBackDate(due, today) : settleDate(due, it.kind, today);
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
  return { id: 'VAT-' + y + 'Q' + q, kind: 'out', cat: 'vat', label: 'VAT payment due ' + formatUK(addDays(r.to, 38)), due: addDays(r.to, 38), amountPence: net, end: r.to, outputPence: out, inputPence: inp };
}

/* ===================== Payments, ageing, VAT return, sales analysis, month end ===================== */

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
/** The number to show: CN-... once approved, otherwise Draft. */
function creditNoteLabel(c) { return /^CN-/.test(String(c && c.id)) ? c.id : 'Draft'; }
function isCreditNote(p) { return p.method === CREDIT_METHOD; }
function isWaiting(x) { return !!(x && !x.void && x.approval && x.approval.status === 'Waiting'); }
/** The owner can send an item back to the clerk with a reason. It stays out of the reports until it is approved. */
function isSentBack(x) { return !!(x && !x.void && x.approval && x.approval.status === 'Changes requested'); }
function isHeld(x) { return isWaiting(x) || isSentBack(x); }
/** Returns a copy of the approval, marked Changes requested. A reason is required. */
function sendBack(approval, reason, by, date) {
  var why = String(reason || '').trim();
  if (!why) return { ok: false, problems: ['Enter what the clerk should change.'] };
  var a = {}; Object.keys(approval || {}).forEach(function (k) { a[k] = approval[k]; });
  a.status = 'Changes requested'; a.reason = why; a.by = by; a.date = date;
  return { ok: true, problems: [], approval: a };
}
/** Invoices that count in the reports: not void and not waiting for approval. */
function reportInvoices(invoices) { return (invoices || []).filter(function (i) { return !i.void && !isHeld(i); }); }
/** Where an invoice is in its life. Void and Waiting for approval come first, then the money, then whether it was sent. */
function invoiceStatus(inv, payments, today) {
  if (inv.void) return inv.void.withdrawn ? 'Withdrawn' : 'Void';
  if (isWaiting(inv)) return 'Waiting for approval';
  if (isSentBack(inv)) return 'Changes requested';
  var paid = 0, credit = 0;
  (payments || []).forEach(function (p) { if (p.invoice === inv.number && !p.pending) { if (isCreditNote(p)) credit += p.amountPence; else paid += p.amountPence; } });
  if (inv.totals.gross - paid - credit <= 0) return credit > 0 ? 'Credited' : 'Paid';
  if (today && inv.dueDate < today) return 'Overdue';
  if (paid > 0) return 'Part paid';
  if (credit > 0) return 'Part credited';
  return inv.sentAt ? 'Sent' : 'Generated';
}
var CREDIT_METHOD = 'Credit note';
/** The life of an invoice, in order. Used by the screens and the README. */
var INVOICE_STATUSES = [
  { name: 'Waiting for approval', means: 'Generated by the clerk and over the approval limit. Not counted in reports yet.', next: 'Owner', buttons: 'Approve, Request changes, Void (owner); Withdraw (clerk)', goes: 'Becomes Generated once the owner approves it, Changes requested, Void or Withdrawn. The owner and the date are kept.' },
  { name: 'Changes requested', means: 'The owner sent it back to the clerk with a reason. It keeps its number and stays out of the reports.', next: 'Sales (clerk)', buttons: 'Resubmit, Withdraw (clerk); Void (owner)', goes: 'Becomes Waiting for approval again when the clerk resubmits it, or Void (owner) or Withdrawn (clerk) if it is not needed.' },
  { name: 'Generated', means: 'Numbered and final, but not yet sent to the customer. It was made from a delivered delivery note.', next: 'Sales (clerk or owner)', buttons: 'Print or save as PDF, Make Gmail draft, Mark as sent, Void', goes: 'Sent, once someone chooses Mark as sent. A Gmail draft does not count as sent.' },
  { name: 'Sent', means: 'Emailed or given to the customer, with the date and who sent it, and inside its payment terms.', next: 'The customer pays', buttons: 'Print or save as PDF, Record payment, Credit note, Void', goes: 'Part paid, Paid, Overdue, Credited or Void.' },
  { name: 'Part credited', means: 'A credit note has cut what is owed, but some is still owed. It sits with the Sent invoices.', next: 'Payments (clerk or owner)', buttons: 'Request credit note', goes: 'Paid, Overdue or Credited.' },
  { name: 'Part paid', means: 'Some money has arrived. Some is still owed. It sits with the Sent invoices.', next: 'Payments (clerk or owner)', buttons: 'Record payment, Credit note', goes: 'Paid, Overdue or Credited.' },
  { name: 'Overdue', means: 'Past its due date and still owed.', next: 'Payments (clerk or owner)', buttons: 'Create reminder draft, Log call, Record payment', goes: 'Paid or Credited. Shown in Aged debtors.' },
  { name: 'Paid', means: 'Everything owed has been received.', next: 'Nobody', buttons: 'None', goes: 'Counted in Payments received in the month-end pack.' },
  { name: 'Credited', means: 'Cancelled in full or part by a credit note. A reason is always kept. Credit notes need the owner to approve them.', next: 'Owner approves', buttons: 'Approve credit note', goes: 'Counted in Credit notes and adjustments in the month-end pack.' },
  { name: 'Withdrawn', means: 'The clerk took back an invoice that had a number but was never approved, with a reason. The record and its number are kept, never deleted. The delivery note can be invoiced again and gets a new number.', next: 'Sales (clerk or owner), if the work is still needed', buttons: 'None', goes: 'Left out of every report.' },
  { name: 'Void', means: 'Cancelled by the owner with a reason, before any payment. The number stays on the Invoices list. The delivery note can be invoiced again and gets a new number.', next: 'Sales (clerk or owner), if the work is still needed', buttons: 'None', goes: 'Left out of every report.' }
];
var ORDER_STATUSES = [
  { name: 'Open', means: 'Taken from the customer. Not yet delivered.', buttons: 'Create delivery note, Cancel order' },
  { name: 'Part delivered', means: 'Some of the quantity has been delivered and the rest is still to send.', buttons: 'Create delivery note' },
  { name: 'Delivered', means: 'Everything on the order has been delivered. Invoices are generated from its delivery notes.', buttons: 'None here: generate the invoice from the delivery note' },
  { name: 'Invoiced', means: 'Everything has been delivered and invoiced.', buttons: 'None' },
  { name: 'Cancelled', means: 'Cancelled before anything was delivered. It keeps its number.', buttons: 'None' }
];
var DELIVERY_STATUSES = [
  { name: 'Ready to despatch', means: 'The goods are picked and the note is made. It shows no prices.', buttons: 'Mark as delivered' },
  { name: 'Delivered', means: 'The goods arrived. The date and who received them are kept.', buttons: 'Generate invoice' }
];
var QUOTE_STATUSES = [
  { name: 'Draft', means: 'Being written. The customer has not seen it.', buttons: 'Mark as sent, Delete' },
  { name: 'Sent', means: 'Marked as sent, with the date and who sent it. Open until its valid-until date.', buttons: 'Mark accepted, Mark declined' },
  { name: 'Accepted', means: 'The customer said yes.', buttons: 'Turn into order' },
  { name: 'Declined', means: 'The customer said no.', buttons: 'Reopen as draft' },
  { name: 'Expired', means: 'Sent, but past its valid-until date with no answer.', buttons: 'Reopen as draft' }
];
/** Quote status for the screen: a Sent quote past its valid-until date is Expired. */
function quoteStatus(q, today) { return q.status === 'Sent' && today && q.validUntil < today ? 'Expired' : q.status; }
/** Quotes get QUO-YYYY-NNNN when they are marked as sent. A draft shows Draft and has no number. */
function nextQuoteNumber(quotes, year) {
  return nextDocNumber('QUO', year, (quotes || []).map(function (q) { return q.number; }));
}

/* ---------- Orders and delivery notes ---------- */
/** How much of each order line is already on a delivery note (any status). */
function orderLineDone(order, dns, sku) {
  var n = 0;
  (dns || []).forEach(function (d) { if (d.order === order.number) d.lines.forEach(function (l) { if (l.sku === sku) n += l.qty; }); });
  return n;
}
function orderDeliveredQty(order, dns, sku) {
  var n = 0;
  (dns || []).forEach(function (d) { if (d.order === order.number && d.status === 'Delivered') d.lines.forEach(function (l) { if (l.sku === sku) n += l.qty; }); });
  return n;
}
function orderRemaining(order, dns) {
  return order.lines.map(function (l) { return { sku: l.sku, description: l.description, ordered: l.qty, cancelled: l.cancelled || 0, remaining: l.qty - (l.cancelled || 0) - orderLineDone(order, dns, l.sku) }; });
}
/** Open, Part delivered, Delivered, Invoiced or Cancelled. Worked out from the delivery notes, so it can never disagree with them. */
function orderStatus(order, dns, invoices) {
  if (order.cancelled) return 'Cancelled';
  var tot = 0, got = 0;
  order.lines.forEach(function (l) { var want = l.qty - (l.cancelled || 0); tot += want; got += Math.min(want, orderDeliveredQty(order, dns, l.sku)); });
  if (got <= 0) return 'Open';
  if (got < tot) return 'Part delivered';
  var mine = (dns || []).filter(function (d) { return d.order === order.number && d.status === 'Delivered'; });
  var live = function (n) { var inv = findByKey(invoices || [], 'number', n); return !!inv && !inv.void; };
  return mine.length && mine.every(function (d) { return d.invoice && live(d.invoice); }) ? 'Invoiced' : 'Delivered';
}
function buildOrder(input, ctx, number) {
  var client = findByKey(ctx.clients, 'id', input.clientId), lines = [];
  input.lines.forEach(function (l) {
    var sku = String(l.sku || '').trim(), q = parseQty(l.qty), prod = findByKey(ctx.products, 'sku', sku);
    if (!sku && !String(l.qty || '').trim()) return;
    lines.push({ sku: prod ? prod.sku : sku, description: prod ? productName(prod) : '', qty: q.ok ? q.value : 0 });
  });
  return { number: number, date: input.date || ctx.today, clientId: client.id, client: { id: client.id, name: client.name }, quote: input.quote || '', lines: lines, cancelled: null, hist: [] };
}
function productName(p) { return p.colour && String(p.name).indexOf(p.colour) < 0 ? p.name + ', ' + p.colour : p.name; }
/** What is being delivered now: input.lines is [{ sku, qty }]. Empty quantities are left off. */
function checkDelivery(order, dns, input) {
  var errs = [], any = false, rem = orderRemaining(order, dns);
  (input.lines || []).forEach(function (l) {
    var r = findByKey(rem, 'sku', l.sku), raw = String(l.qty === undefined || l.qty === null ? '' : l.qty).trim();
    if (raw === '' || raw === '0') return;
    var q = parseQty(raw);
    if (!q.ok) { errs.push({ sku: l.sku, text: 'Enter a whole-number quantity for ' + l.sku + ', like 50.' }); return; }
    if (!r || q.value > r.remaining) { errs.push({ sku: l.sku, text: 'Enter a quantity of ' + (r ? r.remaining : 0) + ' or less for ' + l.sku + ', the amount still to deliver.' }); return; }
    any = true;
  });
  if (!errs.length && !any) errs.push({ sku: '', text: 'Enter a quantity for at least one line.' });
  return errs;
}
function buildDelivery(order, input, number, date) {
  var lines = [];
  order.lines.forEach(function (ol) {
    var l = findByKey(input.lines || [], 'sku', ol.sku), raw = l ? String(l.qty).trim() : '';
    if (raw === '' || raw === '0') return;
    lines.push({ sku: ol.sku, description: ol.description, qty: parseQty(raw).value });
  });
  return { number: number, date: date, order: order.number, clientId: order.client.id, client: order.client, lines: lines, status: 'Ready to despatch', deliveredDate: '', receivedBy: '', invoice: '', hist: [] };
}
function checkMarkDelivered(input, today, orderDate, reviews) {
  var errs = [], by = String(input.receivedBy || '').trim(), d = normaliseDate(input.date);
  if (!by) errs.push({ field: 'dnBy', text: 'Enter the name of the person who received the goods.' });
  if (!d) errs.push({ field: 'dnDate', text: 'Enter a real delivered date, such as 14 Dec 2026.' });
  else if (today && daysBetween(today, d) > 0) errs.push({ field: 'dnDate', text: 'Enter a delivered date that is not in the future.' });
  else if (orderDate && d < orderDate) errs.push({ field: 'dnDate', text: 'Enter a delivered date on or after the order date.' });
  else if (reviews && lockProblem(reviews, d)) errs.push({ field: 'dnDate', text: lockProblem(reviews, d) });
  return errs;
}
/** The invoice is never typed: it copies the delivery note's client and lines. */
function invoiceInputFromDelivery(dn, today, order) {
  /* A volume discount qualifies on the quantity ordered, so a part delivery of a large order still gets it. */
  function ordered(sku) { var t = 0; ((order && order.lines) || []).forEach(function (l) { if (l.sku === sku) t += Number(l.qty) || 0; }); return t; }
  return { clientId: dn.clientId, issueDate: today, lines: dn.lines.map(function (l) { return (order ? { sku: l.sku, qty: String(l.qty), qualifyQty: ordered(l.sku) } : { sku: l.sku, qty: String(l.qty) }); }) };
}

/* ---------- Owner settings: approval limit, discount rules, early payment discount, expected sales and regular costs ---------- */
var DEFAULT_SETTINGS = {
  approvalThresholdPence: 500000,
  cashDiscount: null,
  discountRules: [
    { id: 'R1', kind: 'trade', label: 'Trade discount', pct: 10, clientIds: ['C02'], reason: 'Trade discount' },
    { id: 'R2', kind: 'volume', label: 'Volume discount', pct: 5, minQty: 500, reason: 'Volume discount, 500 or more' }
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
  return why;
}
/** Checks on the Settings form. Returns a list of problems, each one a plain sentence that says what to do. */
function checkSettings(st) {
  var p = [];
  if (!(st.approvalThresholdPence > 0)) p.push('Enter an approval limit above zero, like 5000.');
  if (st.cashDiscount && !(st.cashDiscount.pct > 0 && st.cashDiscount.pct < 100 && st.cashDiscount.days > 0)) p.push('Enter both early payment discount boxes, or clear both.');
  (st.discountRules || []).forEach(function (r) {
    if (!(r.pct > 0 && r.pct < 100)) p.push('Enter a percentage between 0 and 100 for ' + r.label + ', such as 10.');
    if (!String(r.reason || '').trim()) p.push('Enter the reason for ' + r.label + '.');
    if (r.kind === 'volume' && !(r.minQty > 0)) p.push('Enter the quantity where ' + r.label + ' starts.');
  });
  (st.assumptions || []).forEach(function (a) {
    if (!String(a.label || '').trim()) p.push('Name the forecast line, for example Rent.');
    if (!(a.amountPence > 0)) p.push('Enter an amount above zero for ' + (a.label || 'the forecast line') + ', like 850.');
    if (!normaliseDate(a.start)) p.push('Enter a real first date for ' + (a.label || 'the forecast line') + '.');
    if (ASSUMPTION_FREQS.indexOf(a.freq) < 0) p.push((a.label || 'A forecast line') + ': select how often it happens.');
  });
  return p;
}
/**
 * One cash flow forecast for any From/To dates, shown by day, week or month.
 * The forecast starts today, so a From date before today counts as today. Money due before From still moves the opening balance.
 * opts: { today, from, to, by: 'day'|'week'|'month', opening, minimum, items, settle }. Periods come back in `weeks` (same fields as buildWeekly).
 */
function buildCashPeriods(opts) {
  var today = normaliseDate(opts.today);
  if (!today) return { ok: false, problems: ['Enter a real date for today, such as 14 Dec 2026.'] };
  var open = toPence(typeof opts.opening === 'number' || typeof opts.opening === 'string' ? opts.opening : null);
  if (open === null) return { ok: false, problems: ['Enter your bank balance like 2400 or 2400.50 (a minus sign is fine if you are overdrawn).'] };
  var min = opts.minimum === undefined || opts.minimum === '' ? DEFAULT_MINIMUM_PENCE : toPence(typeof opts.minimum === 'number' || typeof opts.minimum === 'string' ? opts.minimum : null);
  if (min === null || min < 0) return { ok: false, problems: ['Enter an amount like 500 or 500.00.'] };
  var from = normaliseDate(opts.from) || today, to = normaliseDate(opts.to) || addDays(from, 90), by = opts.by === 'day' || opts.by === 'month' ? opts.by : 'week';
  if (to < from) return { ok: false, problems: ['Enter a To date on or after the From date.'] };
  if (daysBetween(from, to) > 400) return { ok: false, problems: ['Enter dates less than 13 months apart.'] };
  if (from < today) return { ok: false, problems: ['Enter a From date from today.'] };
  if (to < from) return { ok: false, problems: ['Enter a To date from today.'] };
  var nDays = daysBetween(today, to) + 1, days = [], i;
  for (i = 0; i < nDays; i++) days.push({ date: addDays(today, i), customers: 0, otherIn: 0, suppliers: 0, overdueOut: 0, vat: 0, otherOut: 0, checks: 0 });
  var overdueInPence = 0, overdueIn = 0, later = 0, overdueOutPence = 0, traces = [], problems = [];
  (opts.items || []).forEach(function (it) {
    if (it.paid) return;
    var due = normaliseDate(it.due), amt = it.amountPence !== undefined ? it.amountPence : toPence(it.amount), name = it.label || it.id || 'An item';
    if (!due) { problems.push('Enter a real due date for ' + name + '.'); return; }
    if (amt === null || !isFinite(amt) || amt <= 0) { problems.push('Enter an amount above zero for ' + name + '.'); return; }
    if (opts.settle) due = paysBefore_(it) ? settleBackDate(due, today) : settleDate(due, it.kind, today);
    var d = daysBetween(today, due);
    if (d < 0) {
      if (it.kind === 'in') { overdueInPence += amt; overdueIn++; return; }
      /* an overdue bill is paid on the first working day from today, never on a weekend or bank holiday */
      var od = Math.min(daysBetween(today, settleDate(today, 'out')), nDays - 1);
      days[od].overdueOut += amt; overdueOutPence += amt; if (it.check) days[od].checks++; traces.push({ day: od, kind: 'out', cat: 'overdue', label: it.label || it.id, due: due, amountPence: amt, src: it.src || '' }); return;
    }
    if (d >= nDays) { later++; return; }
    var dy = days[d], cat = it.cat || (it.kind === 'in' ? 'customers' : 'suppliers');
    if (it.kind === 'in') { if (cat === 'other') dy.otherIn += amt; else dy.customers += amt; }
    else if (cat === 'vat') dy.vat += amt; else if (cat === 'other') dy.otherOut += amt; else dy.suppliers += amt;
    if (it.check) dy.checks++;
    traces.push({ day: d, kind: it.kind, cat: cat, label: it.label || it.id, due: due, amountPence: amt, src: it.src || '' });
  });
  var periods = [], cur = null;
  days.forEach(function (dy) {
    if (dy.date < from) return;
    var key = by === 'day' ? dy.date : by === 'month' ? dy.date.slice(0, 7) : weekMonday_(dy.date);
    if (!cur || cur.key !== key) {
      cur = { key: key, index: periods.length, start: dy.date, end: dy.date, customers: 0, otherIn: 0, receipts: 0, suppliers: 0, overdueOut: 0, vat: 0, otherOut: 0, payments: 0, net: 0, opening: 0, closing: 0, checks: 0 };
      periods.push(cur);
    }
    cur.end = dy.date;
    ['customers', 'otherIn', 'suppliers', 'overdueOut', 'vat', 'otherOut', 'checks'].forEach(function (k) { cur[k] += dy[k]; });
  });
  var bal = open;
  days.forEach(function (dy) { if (dy.date < from) bal += dy.customers + dy.otherIn - dy.suppliers - dy.overdueOut - dy.vat - dy.otherOut; });
  var startBal = bal, totalIn = 0, totalOut = 0, lowest = null, below = null, dayBal = bal, lowDay = null, daysBelow = 0;
  /* The lowest balance is read day by day, so every Show by view reports the same low point. */
  days.forEach(function (dy) {
    if (dy.date < from) return;
    dayBal += dy.customers + dy.otherIn - dy.suppliers - dy.overdueOut - dy.vat - dy.otherOut; dy.close = dayBal;
    if (!lowDay || dayBal < lowDay.close) lowDay = dy;
    if (dayBal < min) daysBelow++;
  });
  periods.forEach(function (pd) {
    pd.low = null; pd.lowDate = '';
    days.forEach(function (dy) { if (dy.date >= pd.start && dy.date <= pd.end && (pd.low === null || dy.close < pd.low)) { pd.low = dy.close; pd.lowDate = dy.date; } });
  });
  periods.forEach(function (pd) {
    pd.receipts = pd.customers + pd.otherIn; pd.payments = pd.suppliers + pd.overdueOut + pd.vat + pd.otherOut; pd.net = pd.receipts - pd.payments;
    pd.opening = bal; bal += pd.net; pd.closing = bal; totalIn += pd.receipts; totalOut += pd.payments;
    if (lowest === null || pd.closing < lowest.closing) lowest = pd;
  });
  var lowPeriod = periods.filter(function (pd) { return pd.lowDate === lowDay.date; })[0] || lowest;
  if (lowDay.close < min) below = { index: lowPeriod.index, end: lowDay.date, date: lowDay.date, closingPence: lowDay.close, shortfallPence: min - lowDay.close, days: daysBelow };
  return { ok: true, today: today, from: from, to: to, by: by, openingPence: startBal, minimumPence: min, weeks: periods, totalReceiptsPence: totalIn, totalPaymentsPence: totalOut,
    closingPence: bal, endDate: periods[periods.length - 1].end, lowest: { index: lowPeriod.index, end: lowDay.date, closingPence: lowDay.close }, below: below, daysBelow: daysBelow,
    overdueInPence: overdueInPence, overdueInCount: overdueIn, overdueOutPence: overdueOutPence, later: later, traces: traces, problems: problems };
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
  if (!why) return { ok: false, problems: ['Enter a reason for voiding the invoice.'] };
  if (paidPence(inv.number, payments) > 0) return { ok: false, problems: [inv.number + ' has payments or credit on it, so make a credit note instead.'] };
  return { ok: true, problems: [], void: { reason: why, by: by, date: date } };
}
/** A credit note is the only way to reduce an invoice after it was issued. It needs a reason. */
function makeCreditNote(opts) {
  var inv = findByKey(opts.invoices, 'number', opts.invoice), problems = [], reason = String(opts.reason || '').trim();
  var amt = toPence(opts.amount);
  if (!inv) problems.push('Select an invoice from the list.');
  else if (inv.void) return { ok: false, problems: [inv.number + ' is void, so pick another invoice.'] };
  var owed = inv ? outstandingPence(inv, opts.payments) : 0;
  if (amt === null || amt <= 0) problems.push('Enter the credit amount like 12.50.');
  else if (inv && amt > owed) problems.push('Enter a credit of ' + formatMoney(owed) + ' or less, the amount still owed.');
  if (!reason) problems.push('Enter a reason for the credit note.');
  if (problems.length) return { ok: false, problems: problems };
  var yr = +String(opts.date || inv.issueDate).slice(0, 4), allIds = (opts.payments || []).filter(isCreditNote).map(function (p) { return p.id; }).concat(opts.closedIds || []);
  /* Only an approved credit note gets its CN number. Until then it is a draft with a working reference. */
  var id = opts.approved ? nextDocNumber('CN', yr, allIds) : nextDocNumber('DCN', yr, allIds);
  var vatPart = inv.totals.gross ? Math.round(amt * inv.totals.vat / inv.totals.gross) : 0;
  return { ok: true, problems: [], credit: { id: id, invoice: inv.number, date: opts.date, amountPence: amt, netPence: amt - vatPart, vatPence: vatPart, method: CREDIT_METHOD, reason: reason, by: opts.by || '', pending: !opts.approved,
    approval: opts.approved ? { status: 'Approved', by: opts.by || '', date: opts.date } : { status: 'Waiting', by: '', date: '' } } };
}
/** Month-end lock. reviews is { '2026-11': { by, date, note } }. */
function lockProblem(reviews, iso) {
  var m = monthOf(iso), r = reviews && reviews[m];
  return r ? 'Enter a date in an open month (' + MONTH_NAMES[+m.slice(5, 7) - 1] + ' ' + m.slice(0, 4) + ' is locked).' : '';
}
/** A month can be locked from the first day of the next month. */
function reviewFrom(month) { return addDays(monthRange(+month.slice(0, 4), +month.slice(5, 7)).to, 1); }
function reviewPack(opts) {
  var m = opts.month, reviews = opts.reviews || {};
  if (reviews[m]) return { ok: false, problems: ['This pack was already reviewed on ' + formatUK(reviews[m].date) + '.'], reviews: reviews };
  if (opts.today < reviewFrom(m)) return { ok: false, problems: ['Lock ' + MONTH_NAMES[+m.slice(5, 7) - 1] + ' ' + m.slice(0, 4) + ' from ' + formatUK(reviewFrom(m)) + '.'], reviews: reviews };
  var todo = opts.me.total - opts.me.ready, note = String(opts.note || '').trim();
  if (todo > 0 && !note) return { ok: false, problems: ['Enter the reason for locking with ' + todo + (todo === 1 ? ' item' : ' items') + ' to check.'], reviews: reviews };
  var out = {}; Object.keys(reviews).forEach(function (k) { out[k] = reviews[k]; });
  out[m] = { by: opts.by, date: opts.today, note: note, open: todo, snapshot: opts.me };
  return { ok: true, problems: [], reviews: out };
}
function makeAdjustment(opts) {
  var problems = [], amt = toPence(opts.amount), reason = String(opts.reason || '').trim();
  if (amt === null || amt === 0) problems.push('Enter the adjustment amount like 25.00 or -25.00.');
  if (!reason) problems.push('Enter a reason for the adjustment.');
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
  if (!input.invoice) add('Select the invoice the money is for.');
  else if (!inv) add('Select an invoice from the Invoices list.');
  else {
    owed = outstandingPence(inv, payments);
    if (owed <= 0) { add('Select an invoice that is still owed, because ' + inv.number + ' is paid in full.'); owed = null; }
  }
  var d = normaliseDate(input.date);
  if (!d) add('Enter a real payment date, such as 14 Dec 2026.');
  else {
    if (today && daysBetween(today, d) > 0) add('Enter today or an earlier day as the payment date.');
    if (inv && daysBetween(inv.issueDate, d) < 0) add('Enter a payment date on or after the invoice date, ' + formatUK(inv.issueDate) + '.');
  }
  var amt = toPence(input.amount === undefined ? null : input.amount);
  if (String(input.amount === undefined || input.amount === null ? '' : input.amount).trim() === '') add('Enter the amount received, like 250.00.');
  else if (amt === null) add('Enter the amount received as a number, like 250.00.');
  else if (amt <= 0) add('Enter an amount received above zero.');
  else if (owed !== null && amt > owed) add('Enter an amount of ' + formatMoney(owed) + ' or less, the amount still owed on ' + inv.number + '.');
  if (PAYMENT_METHODS.indexOf(input.method) < 0) add('Select how the money was paid.');
  return errs;
}

/** Makes the payment record. Call checkPayment first. */
function buildPayment(input, payments) {
  var date = normaliseDate(input.date);
  return { id: nextDocNumber('PAY', +date.slice(0, 4), (payments || []).map(function (p) { return p.id; })), invoice: input.invoice, date: date, amountPence: toPence(input.amount), method: input.method };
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
    if (!f) problems.push('Enter a real From date, such as 14 Dec 2026.');
    if (!t) problems.push('Enter a real To date, such as 14 Dec 2026.');
    if (f && t && f > t) problems.push('Enter a From date on or before the To date.');
    if (problems.length) return { ok: false, problems: problems };
    r = { from: f, to: t }; label = periodName(f, t);
  } else return { ok: false, problems: ['Select one of the periods from the list.'] };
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
 * VAT return for the invoices ISSUED in one month ('YYYY-MM'): VAT on sales by rate.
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
 * Returns { rows: [{ item, source, detail, status, note }], ready, total }. status is 'Ready' or 'Check'.
 */
function monthWord_(m) { return MONTH_NAMES[+m.slice(5, 7) - 1]; }
function buildMonthEnd(opts) {
  var m = opts.month, rows = [], P = opts.period || m, one = !opts.period;
  // A period that has ended shows its final result: ageing as at its last day, and live data checks are not repeated for it.
  var endIso = opts.period ? opts.period.to : monthRange(+m.slice(0, 4), +m.slice(5, 7)).to, past = opts.today > endIso, asAt = past ? endIso : opts.today;
  var when = one ? 'this month' : 'in this period', wordP = one ? monthWord_(m) : opts.period.label;
  var inv = opts.invoices.filter(function (i) { return inPeriod(i.issueDate, P); });
  var nums = inv.map(function (i) { return i.number; });
  /* only final INV numbers are checked: a draft has no number yet, whatever month it is dated in */
  var np = findNumberProblems((opts.numbered || opts.invoices).filter(function (i) { return /^INV-/.test(String(i.number)); }).map(function (i) { return i.number; }));
  var npText = function (x) { return x.type === 'gap' ? x.number + ' is missing' : x.type === 'repeat' ? x.number + ' is used twice' : x.number + ' is not a valid number'; };
  rows.push({ item: 'Sales invoices generated', source: 'Invoices', detail: inv.length + (inv.length === 1 ? ' invoice' : ' invoices'), todo: np.length ? 'Find invoice ' + np[0].number : '',
    status: np.length ? 'Check' : 'Ready', note: np.length ? 'Invoice numbers: ' + npText(np[0]) + '.' : 'Invoice numbers: no gaps.' });
  var pay = (opts.payments || []).filter(function (p) { return inPeriod(p.date, P) && !isCreditNote(p) && !p.pending; });
  var payTotal = 0; pay.forEach(function (p) { payTotal += p.amountPence; });
  var orphan = pay.filter(function (p) { return !findByKey(opts.invoices, 'number', p.invoice); });
  rows.push({ item: 'Payments received', source: 'Payments', detail: pay.length + (pay.length === 1 ? ' payment, ' : ' payments, ') + formatMoney(payTotal), todo: orphan.length ? 'Match ' + orphan.length + (orphan.length === 1 ? ' payment to its invoice' : ' payments to their invoices') : '',
    status: orphan.length ? 'Check' : 'Ready', note: orphan.length ? 'Payments: ' + orphan.length + ' with no invoice.' : 'Payments: all matched.' });
  var vs = buildVatSummary(opts.invoices, P, opts.bills, opts.payments);
  rows.push({ item: 'VAT return', source: 'Reports', detail: wordP + (one ? ' only' : '') + ': Output VAT ' + formatMoney(vs.outputVatPence) + ', Input VAT ' + formatMoney(vs.inputVatPence) + ', ' + (vs.netVatDuePence < 0 ? 'Net VAT to reclaim ' + formatMoney(-vs.netVatDuePence) : 'Net VAT due ' + formatMoney(vs.netVatDuePence)), status: 'Ready', note: 'None.' });
  var ag = buildAgeing(opts.sentOnly ? opts.invoices.filter(function (i) { return !!i.sentAt && i.sentAt <= asAt; }) : opts.invoices, opts.payments, asAt);
  var old = { count: ag.bands['61-90'].count + ag.bands['90+'].count, pence: ag.bands['61-90'].pence + ag.bands['90+'].pence };
  rows.push({ item: 'Aged debtors', source: 'Reports', detail: ag.rows.length + ' open, ' + formatMoney(ag.totalPence), todo: old.count ? 'Chase ' + old.count + (old.count === 1 ? ' invoice' : ' invoices') + ' over 60 days overdue (' + formatMoney(old.pence) + ')' : '',
    status: old.count ? 'Check' : 'Ready', note: old.count ? old.count + (old.count === 1 ? ' invoice' : ' invoices') + ' over 60 days overdue, ' + formatMoney(old.pence) + '.' : 'None over 60 days.' });
  var bills = (opts.bills || []).filter(function (b) { return inPeriod(b.due, P); });
  var unsure = past ? [] : bills.filter(function (b) { return b.check; });
  rows.push({ item: 'Supplier invoices', source: 'Cash flow', detail: bills.length + (bills.length === 1 ? ' invoice' : ' invoices') + ' due ' + when, todo: unsure.length ? 'Confirm ' + (unsure.length === 1 ? 'the amount on 1 supplier invoice' : 'the amounts on ' + unsure.length + ' supplier invoices') : '',
    status: unsure.length ? 'Check' : 'Ready', note: unsure.length ? unsure.length + (unsure.length === 1 ? ' amount' : ' amounts') + ' to check.' : (past ? 'None.' : 'No amounts to check.') });
  /* customer details are master data: a customer with no country keeps the month Not ready until it is locked, with the same Check as Maintain customers */
  var noCountry = (opts.clients || []).filter(function (c) { return !vatTreatmentFor(c.country); });
  rows.push({ item: 'Customer details', source: 'Customers and suppliers', detail: (opts.clients || []).length + ' customers', todo: noCountry.length ? 'Add a country' : '',
    status: noCountry.length ? 'Check' : 'Ready', note: noCountry.length ? 'No country set for ' + noCountry.map(function (c) { return c.name; }).join(', ') + ', needed to charge the right VAT.' : 'All have a country.' });
  var cns = (opts.payments || []).filter(function (p) { return inPeriod(p.date, P) && isCreditNote(p) && !p.pending; }), adj = (opts.adjustments || []).filter(function (a) { return (one ? a.month === m : inPeriod(a.date, P)); });
  var cnTotal = 0; cns.forEach(function (p) { cnTotal += p.amountPence; });
  var adjTotal = 0; adj.forEach(function (a) { adjTotal += a.amountPence; });
  var noReason = cns.concat(adj).filter(function (x) { return !String(x.reason || '').trim(); });
  rows.push({ item: 'Credit notes and adjustments', source: 'Credit notes, Month-end pack', todo: noReason.length ? 'Add the reason to ' + noReason.length + (noReason.length === 1 ? ' item' : ' items') : '', detail: cns.length + (cns.length === 1 ? ' credit note, ' : ' credit notes, ') + formatMoney(cnTotal) + '; ' + adj.length + (adj.length === 1 ? ' adjustment, ' : ' adjustments, ') + formatMoney(adjTotal),
    status: noReason.length ? 'Check' : 'Ready', note: noReason.length ? noReason.length + (noReason.length === 1 ? ' item' : ' items') + ' with no reason.' : (cns.length + adj.length ? 'All have a reason.' : 'None.') });
  var heldInv = (opts.numbered || opts.invoices).filter(function (i) { return isHeld(i) && !i.void && inPeriod(i.issueDate, P); });
  var heldCn = (opts.payments || []).filter(function (p) { return isCreditNote(p) && p.pending && inPeriod(p.date, P); });
  var nHeld = heldInv.length + heldCn.length;
  /* an item the owner has sent back is the clerk's to change; one still waiting is the owner's to approve */
  var wInv = heldInv.filter(function (i) { return !isSentBack(i); }), wCn = heldCn.filter(function (c) { return !isSentBack(c); });
  var bInv = heldInv.filter(isSentBack), bCn = heldCn.filter(isSentBack), changes = !wInv.length && !wCn.length && (bInv.length + bCn.length) > 0;
  var useInv = changes ? bInv : wInv, useCn = changes ? bCn : wCn, nUse = useInv.length + useCn.length, adj = changes ? '' : 'waiting ';
  var heldWord = useInv.length && useCn.length ? nUse + ' ' + adj + 'items' : useInv.length ? (useInv.length === 1 ? 'the ' + adj + 'draft invoice' : useInv.length + ' ' + adj + 'draft invoices') : (useCn.length === 1 ? 'the ' + adj + 'credit note' : useCn.length + ' ' + adj + 'credit notes');
  var first = useInv.length ? { tab: 'log', key: useInv[0].number, date: useInv[0].issueDate } : useCn.length ? { tab: 'credits', key: useCn[0].id, date: useCn[0].date } : null;
  rows.push({ item: 'Waiting for approval', source: 'Invoices', detail: nHeld + (nHeld === 1 ? ' item' : ' items'), todo: nHeld ? (changes ? 'Edit and resubmit ' : 'Approve or withdraw ') + heldWord : '', target: first, changes: changes,
    status: nHeld ? 'Check' : 'Ready', note: nHeld ? 'Left out of this pack.' : 'None.' });
  var ready = rows.filter(function (r) { return r.status === 'Ready'; }).length;
  return { month: m, rows: rows, ready: ready, total: rows.length };
}

/** A reminder for an overdue invoice. A draft only: nothing is sent. */
function reminderText(inv, owedPence, today, companyName) {
  var late = daysBetween(inv.dueDate, today);
  var firm = late > 30;
  var subject = (firm ? 'Overdue: ' : 'Reminder: ') + 'invoice ' + inv.number;
  var body = 'Hello,\n\n' +
    (firm ? 'Invoice ' + inv.number + ' for ' + formatMoney(inv.totals.gross) + ' was due on ' + formatUK(inv.dueDate) + ' and is ' + late + ' days overdue.'
          : 'This is a reminder that invoice ' + inv.number + ' for ' + formatMoney(inv.totals.gross) + ' was due on ' + formatUK(inv.dueDate) + '.') + '\n' +
    (owedPence < inv.totals.gross ? 'Thank you for the payment already made. The amount still owed is ' + formatMoney(owedPence) + '.' : 'The amount owed is ' + formatMoney(owedPence) + '.') + '\n\n' +
    (firm ? 'Pay it this week, or tell us when we can expect payment.' : 'If you have already paid, ignore this note.') + '\n\n' +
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
  if (!okExt || (file.type && !okType)) out.push('Select ' + name + ' again as a .jpg or .png picture.');
  else if (file.size > IMAGE_MAX_BYTES) out.push('Select a picture of 2 MB or smaller instead of ' + name + '.');
  else if (!(file.size > 0)) out.push('Select the picture ' + name + ' again, because the file is empty.');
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
  if (!grid.length) return { rows: [], problems: [{ line: 0, text: 'Enter the price list with its heading row, or select a file.', kind: 'format' }], ok: false };
  var head = grid[0].cells.map(function (c) { return c.trim().toLowerCase().replace(/ %$/, ''); });
  var idx = {};
  PRICE_HEADINGS.forEach(function (h) { idx[h] = head.indexOf(h.toLowerCase()); });
  var missing = PRICE_HEADINGS.filter(function (h) { return idx[h] < 0; });
  if (missing.length) {
    return { rows: [], problems: [{ line: grid[0].line, text: 'Enter this heading row at the top of the list: ' + PRICE_HEADINGS.join(', ') + '.', kind: 'format' }], ok: false };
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
      if (!f) add(ln, 'Select the image file ' + imageName + ' with Add product images for line ' + ln + ', or clear the Image cell.', 'image');
      else { used[imageName.toLowerCase()] = true; checkImageFile(f).forEach(function (m) { add(ln, m.replace(/\.$/, ' for line ' + ln + '.'), 'image'); }); }
    }
    if (!code) add(ln, 'Enter the product code on line ' + ln + '.', 'code');
    else {
      if (!/^[A-Za-z0-9][A-Za-z0-9-]*$/.test(code)) add(ln, 'Enter a code on line ' + ln + ' with letters, numbers and hyphens only, and no spaces.', 'characters');
      var key = code.toUpperCase();
      if (seen[key] !== undefined) add(ln, 'Enter the code ' + code + ' on one line only (it is on lines ' + seen[key] + ' and ' + ln + ').', 'code');
      else seen[key] = ln;
    }
    if (!name) add(ln, 'Enter a name for ' + (code || 'the product') + ' on line ' + ln + '.', 'name');
    [['name', name], ['size', size], ['colour', colour]].forEach(function (p) {
      if (p[1] && !SAFE_TEXT.test(p[1])) {
        var bad = p[1].split('').filter(function (c) { return !SAFE_TEXT.test(c); })[0];
        add(ln, 'Enter the ' + p[0] + ' on line ' + ln + ' without the unsupported character (' + (bad.charCodeAt(0) < 32 ? 'a hidden control character' : '"' + bad + '"') + ').', 'characters');
      }
    });
    if (categories.indexOf(cat) < 0) add(ln, 'Select a category on line ' + ln + ' from ' + categories.join(', ') + '.', 'category');
    var price = toPence(priceText);
    if (priceText === '') add(ln, 'Enter the unit price before VAT on line ' + ln + ', like 4.50.', 'price');
    else if (price === null) add(ln, 'Enter the unit price on line ' + ln + ', like 4.50.', 'price');
    else if (price <= 0) add(ln, 'Enter a unit price above zero on line ' + ln + '.', 'price');
    var rate = rateText === '' ? null : Number(rateText.replace(/%$/, ''));
    if (rateText === '') add(ln, 'Enter the VAT rate on line ' + ln + ', like 20, 5 or 0.', 'vat');
    else if (!isFinite(rate) || rate < 0 || rate > 100) add(ln, 'Enter a VAT rate between 0 and 100 on line ' + ln + ', like 20, 5 or 0.', 'vat');
    if (problems.length === before) rows.push({ sku: code.toUpperCase(), name: name, category: cat, size: size, colour: colour, pricePence: price, vatRate: rate, image: imageName });
  });
  if (!grid.slice(1).length) add(0, 'Enter at least one product line to the price list.');
  files.forEach(function (f) {
    if (!used[String(f.name).toLowerCase()]) add(0, 'Enter the exact file name ' + f.name + ' in the Image column, or remove it from the added images.', 'image');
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
var ALL_TABS = ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue', 'cash', 'salesby', 'ageing', 'vat', 'pack'];
var ROLE_DEFS = {
  owner: {
    label: 'Owner',
    sees: 'Everything, including Users and Settings.',
    does: 'Approves work, sets the rules and runs the reports.',
    tabs: ALL_TABS.concat(['users', 'settings']),
    actions: ['issueInvoice', 'recordPayment', 'editProducts', 'editPrices', 'editClients', 'sendReminders', 'editCash', 'markCall', 'viewReports', 'downloadPack', 'emailPack', 'reviewPack', 'adjustPack', 'creditNote', 'manageUsers', 'approve', 'voidInvoice', 'markSent', 'quotes', 'settings']
  },
  clerk: {
    label: 'Accounts clerk',
    sees: 'Sales, Payments, and the product and customer lists. No reports.',
    does: 'Writes quotes, takes orders and raises invoices.',
    tabs: ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue'],
    actions: ['issueInvoice', 'recordPayment', 'editProducts', 'editClients', 'sendReminders', 'creditNote', 'markSent', 'quotes']
  },
  accountant: {
    label: 'Accountant',
    sees: 'Reports and the month-end pack.',
    does: 'Reviews the reports and locks the month.',
    tabs: ['cash', 'salesby', 'ageing', 'vat', 'pack'],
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
/** Checks for the Invite form. Returns a list of problems, each one a plain sentence that says what to do. */
function checkInvite(users, inv) {
  var p = [], name = String(inv.name || '').trim(), email = String(inv.email || '').trim();
  if (!name) p.push('Enter the person\'s name.');
  if (!email) p.push('Enter their Google account email.');
  else if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) p.push('Enter the email like name@example.com.');
  else if (findUser(users, email)) p.push('Change the role of ' + email + ', who is already on the list.');
  if (!rolesOf(inv.role).length) p.push('Select at least one of Owner, Accounts clerk or Accountant.');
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
  if (!u) return { ok: false, problems: ['Refresh the page.'], users: users };
  if (!rolesOf(role).length) return { ok: false, problems: ['Select at least one role.'], users: users };
  if (hasRole(u, 'owner') && !hasRole(role, 'owner') && u.status === 'Active' && ownersLeft(users, u.email) === 0) return { ok: false, problems: ['Select another person as an Owner first.'], users: users };
  return { ok: true, problems: [], users: users.map(function (x) { return x === u ? { name: x.name, email: x.email, role: rolesText(role), status: x.status, lastActive: x.lastActive } : x; }) };
}
function removeUser(users, email) {
  var u = findUser(users, email);
  if (!u) return { ok: false, problems: ['Refresh the page.'], users: users };
  if (hasRole(u, 'owner') && u.status === 'Active' && ownersLeft(users, u.email) === 0) return { ok: false, problems: ['Select another person as an Owner first.'], users: users };
  return { ok: true, problems: [], users: users.map(function (x) { return x === u ? { name: x.name, email: x.email, role: x.role, status: 'Removed', lastActive: x.lastActive } : x; }) };
}
/** Edit a person: name, email and roles. The same checks as adding a person. */
function updateUser(users, email, input) {
  var u = findUser(users, email);
  if (!u) return { ok: false, problems: ['Refresh the page.'], users: users };
  var others = users.filter(function (x) { return x !== u; }), p = checkInvite(others, input);
  if (!p.length && hasRole(u, 'owner') && !hasRole(input.role, 'owner') && u.status === 'Active' && ownersLeft(users, u.email) === 0) p.push('Select another person as an Owner first.');
  if (p.length) return { ok: false, problems: p, users: users };
  return { ok: true, problems: [], users: users.map(function (x) { return x === u ? { name: String(input.name).trim(), email: String(input.email).trim(), role: rolesText(input.role), status: x.status, lastActive: x.lastActive } : x; }) };
}
/** Give a removed person their access back. */
function restoreUser(users, email) {
  var u = findUser(users, email);
  if (!u || u.status !== 'Removed') return { ok: false, problems: ['Refresh the page.'], users: users };
  return { ok: true, problems: [], users: users.map(function (x) { return x === u ? { name: x.name, email: x.email, role: x.role, status: x.lastActive ? 'Active' : 'Invited', lastActive: x.lastActive } : x; }) };
}
