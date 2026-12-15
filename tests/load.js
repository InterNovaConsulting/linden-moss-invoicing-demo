// Loads src/Core.gs (and optionally Code.gs with mocked Google services) into a sandbox.
const fs = require('fs'), path = require('path'), vm = require('vm');
const src = f => fs.readFileSync(path.join(__dirname, '..', 'src', f), 'utf8');

function loadCore() {
  const c = {}; vm.createContext(c); vm.runInContext(src('Core.gs'), c); return c;
}

function parseCsv(text) {
  const rows = []; let row = [], cur = '', q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; }
    else if (ch === '"') q = true;
    else if (ch === ',') { row.push(cur); cur = ''; }
    else if (ch === '\n') { row.push(cur); rows.push(row); row = []; cur = ''; }
    else cur += ch;
  }
  return rows;
}
function typed(v) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(v)) { const [y, m, d] = v.split('-').map(Number); return new Date(y, m - 1, d); }
  if (v === 'TRUE') return true; if (v === 'FALSE') return false;
  if (/^-?\d+(\.\d+)?$/.test(v) && !/^0\d/.test(v)) return Number(v);
  return v;
}
function csvValues(name) { return parseCsv(fs.readFileSync(path.join(__dirname, '..', 'src', 'csv', name), 'utf8')).map((r, i) => i === 0 ? r : r.map(typed)); }

function a1(ref) { const m = /^([A-Z]+)(\d+)$/.exec(ref); return [+m[2], m[1].split('').reduce((n, c) => n * 26 + c.charCodeAt(0) - 64, 0)]; }

class MockSheet {
  constructor(name, values, hooks) { this.name = name; this.values = values.map(r => r.slice()); this.hooks = hooks || {}; this.formulas = {}; }
  getDataRange() { return { getValues: () => this.values.map(r => r.slice()) }; }
  getLastRow() { return this.values.length; }
  _cell(r, c) { return (this.values[r - 1] || [])[c - 1]; }
  getRange(a, b, c, d) {
    const self = this;
    if (typeof a === 'string') { const [x, y] = a.split(':'); const [r, col] = a1(x); if (!y) return self.getRange(r, col, 1, 1); const [r2, c2] = a1(y); return self.getRange(r, col, r2 - r + 1, c2 - col + 1); }
    const r0 = a, c0 = b, nr = c || 1, nc = d || 1;
    return {
      getValue() { const v = self._cell(r0, c0); return v === undefined ? '' : v; },
      getValues() { const out = []; for (let i = 0; i < nr; i++) { const row = []; for (let j = 0; j < nc; j++) { const v = self._cell(r0 + i, c0 + j); row.push(v === undefined ? '' : v); } out.push(row); } return out; },
      setValues(vals) {
        if (self.hooks.failWrite) throw new Error('disk full');
        vals.forEach((row, i) => row.forEach((v, j) => { while (self.values.length < r0 + i) self.values.push([]); self.values[r0 + i - 1][c0 + j - 1] = v; }));
      },
      setValue(v) { while (self.values.length < r0) self.values.push([]); self.values[r0 - 1][c0 - 1] = v; },
      setFormula(f) { self.formulas[r0 + ',' + c0] = f; },
      setFormulas(rows) { rows.forEach((row, i) => row.forEach((f, j) => { self.formulas[(r0 + i) + ',' + (c0 + j)] = f; })); },
      clearContent() { for (let i = 0; i < nr; i++) for (let j = 0; j < nc; j++) if (self.values[r0 + i - 1]) self.values[r0 + i - 1][c0 + j - 1] = ''; }
    };
  }
  clear() { this.values = []; }
  protect() { const p = { editors: ['owner@example.com', 'x@example.com'], domain: true, setDescription() { return p; }, getEditors() { return p.editors; }, removeEditors(l) { p.editors = p.editors.filter(e => !l.includes(e)); return p; }, canDomainEdit: () => p.domain, setDomainEdit(v) { p.domain = v; return p; } }; this.protection = p; return p; }
  appendRow(row) { if (this.hooks.failWrite) throw new Error('disk full'); this.values.push(row.slice()); }
}

function loadApp(opts) {
  opts = opts || {};
  const log = { locks: [], released: 0, props: {}, alerts: [], drafts: [], sent: 0, files: [] };
  const sheets = {
    'Product list': new MockSheet('Product list', csvValues('product_list.csv')),
    'Customers and suppliers': new MockSheet('Customers and suppliers', csvValues('clients_suppliers.csv')),
    'Sales log': new MockSheet('Sales log', csvValues('sales_log.csv'), opts.logHooks),
    'Invoice register': new MockSheet('Invoice register', csvValues('invoice_register.csv'), opts.regHooks),
    'Supplier invoices': new MockSheet('Supplier invoices', csvValues('supplier_invoices.csv')),
    'Payments': new MockSheet('Payments', csvValues('payments.csv')),
    'Payments received': new MockSheet('Payments received', [['', ''], ['Invoice no', ''], ['Payment date', ''], ['Amount', ''], ['Method', '']]),
    'Price list import': new MockSheet('Price list import', []),
    'Issue an invoice': new MockSheet('Issue an invoice', [['', ''], ['Customer', ''], ['Date', ''], [], ['Product code', 'Quantity', 'Unit price']]),
    'Users': new MockSheet('Users', csvValues('users.csv')),
    'Cash flow': new MockSheet('Cash flow', [])
  };
  const today = opts.today || new Date(2026, 11, 14);
  const props = Object.assign({}, opts.props || {});
  const g = {
    Date: class extends Date { constructor(...a) { if (a.length === 0) super(today.getTime()); else super(...a); } },
    SpreadsheetApp: {
      getActive: () => ({ getSheetByName: n => sheets[n] || null, getSpreadsheetTimeZone: () => 'Europe/London', insertSheet: n => (sheets[n] = new MockSheet(n, [])) }),
      flush() {}, getUi: () => ({ alert: (...a) => log.alerts.push(a.join(' | ')), ButtonSet: { OK: 'OK', OK_CANCEL: 'OK_CANCEL' },
        createMenu: n => { const m = { items: [], addItem(t, f) { this.items.push([t, f]); return this; }, addSeparator() { return this; }, addToUi() { log.menu = { name: n, items: this.items }; } }; return m; } })
    },
    Session: { getActiveUser: () => ({ getEmail: () => (opts.user === undefined ? 'hannah.linden@example.com' : opts.user) }) },
    LockService: { getScriptLock: () => ({
      waitLock(ms) { if (opts.lockBusy) throw new Error('Could not obtain lock after ' + ms + ' ms'); log.locks.push(ms); },
      releaseLock() { log.released++; } }) },
    PropertiesService: { getScriptProperties: () => ({ getProperty: k => (k in props ? props[k] : null), setProperty: (k, v) => { props[k] = v; log.props[k] = v; } }) },
    Utilities: {
      formatDate: (d, tz, fmt) => { if (fmt !== 'yyyy-MM-dd') throw new Error('mock only knows yyyy-MM-dd'); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); },
      newBlob: (data, type, name) => ({ data, type, name, getAs(t) { return { data, type: t, name: this.name.replace(/\.html$/, '.pdf'), setName(n) { this.name = n; return this; } }; } })
    },
    DriveApp: { getFolderById: id => ({ getFilesByName: n => { const l = (opts.imageFiles || []).filter(f => f.name === n); let i = 0; return { hasNext: () => i < l.length, next: () => { const f = l[i++]; return { getName: () => f.name, getMimeType: () => f.type, getSize: () => f.size }; } }; }, getFiles: () => { const l = opts.imageFiles || []; let i = 0; return { hasNext: () => i < l.length, next: () => { const f = l[i++]; return { getName: () => f.name, getMimeType: () => f.type, getSize: () => f.size }; } }; }, createFile: blob => { log.files.push({ folder: id, blob }); return { getUrl: () => 'https://drive.example.com/file/' + blob.name }; } }) },
    GmailApp: { createDraft: (to, subject, body, o) => { log.drafts.push({ to, subject, body, o }); return {}; }, sendEmail() { log.sent++; } }
  };
  const c = Object.assign(vm.createContext(g)); // context is g
  vm.runInContext(src('Core.gs') + '\n' + src('Code.gs'), c);
  return { app: g, sheets, log, props };
}
module.exports = { loadCore, loadApp, csvValues, src };
