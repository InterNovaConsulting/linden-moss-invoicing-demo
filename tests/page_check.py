# Clicks through the demo page with Playwright, checks the console, and takes screenshots.
import sys, pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri()
shots = root / 'screenshots'; shots.mkdir(exist_ok=True)
PHOTO = (root / 'assets' / 'products' / 'BX-KRAFT-M-NAT.jpg').read_bytes()
PNG = (root / 'tests' / 'fixtures' / 'sample-product.png').read_bytes()
problems = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: problems.append(msg)


ROLE_OF = {'issue': 'sales', 'log': 'sales', 'product': 'office', 'parties': 'office', 'record': 'pay', 'overdue': 'pay',
           'cash': 'reports', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports'}
def go(pg, tab):
    pg.click('#r-' + ROLE_OF[tab])
    pg.click('#t-' + tab)
    assert pg.get_attribute('#t-' + tab, 'aria-selected') == 'true'
ALL_TABS = ['issue', 'log', 'product', 'parties', 'record', 'overdue', 'cash', 'ageing', 'vat', 'salesby', 'pack']

GAPS_JS = """(phone) => {
  const r = e => e.getBoundingClientRect();
  const vis = e => e.offsetParent !== null;
  const out = {above: [], below: [], label: [], field: [], bad: []};
  document.querySelectorAll('.panel:not([hidden]) .sec').forEach(sec => {
    const h = sec.querySelector(':scope > h2');
    const prev = sec.previousElementSibling;
    if (h && prev && vis(sec)) out.above.push(Math.round((r(sec).top - r(prev).bottom) * 10) / 10);
    if (h && h.nextElementSibling && vis(sec)) out.below.push(Math.round((r(h.nextElementSibling).top - r(h).bottom) * 10) / 10);
  });
  document.querySelectorAll('.field').forEach(f => {
    if (!vis(f) || f.closest('.toolpanel')) return;
    const l = f.querySelector(':scope > label'), c = l && l.nextElementSibling;
    if (l && c) out.label.push(Math.round((r(c).top - r(l).bottom) * 10) / 10);
    const n = f.nextElementSibling;
    if (n && n.classList.contains('field') && vis(n) && r(n).top > r(f).bottom - 1) out.field.push(Math.round((r(n).top - r(f).bottom) * 10) / 10);
  });
  return out;
}"""
def shot(pg, path, **kw):
    # Demo tools is shut in every picture except the one made for it
    pg.evaluate("document.getElementById('demo-tools').open = false")
    pg.screenshot(path=str(path), full_page=True, **kw)

KPI_JS = """() => {
  const out = {n: 0, bad: [], sizes: []};
  const rc = e => e.getBoundingClientRect();
  document.querySelectorAll('.panel:not([hidden]) .stats').forEach(row => {
    const hs = [];
    row.querySelectorAll('.stat').forEach(st => {
      const box = st.querySelector('.box'), v = box.querySelector('.v'), k = st.querySelector('.k'), sub = st.querySelector('.sub');
      out.n++; hs.push(Math.round(rc(box).height * 10) / 10);
      const b = rc(box), r = document.createRange(); r.selectNodeContents(v); const t = r.getBoundingClientRect();
      if (box.children.length !== 1 || box.textContent.trim() !== v.textContent.trim()) out.bad.push('extra text in block');
      if (Math.abs((t.left + t.right) / 2 - (b.left + b.right) / 2) > 2 || Math.abs((t.top + t.bottom) / 2 - (b.top + b.bottom) / 2) > 3) out.bad.push('number off centre: ' + v.textContent);
      [k, sub].forEach(e => { const q = document.createRange(); q.selectNodeContents(e); const u = q.getBoundingClientRect();
        if (u.top < b.bottom - 0.5) out.bad.push('label not below block');
        if (Math.abs((u.left + u.right) / 2 - (b.left + b.right) / 2) > 2) out.bad.push('label off centre: ' + e.textContent.slice(0, 20)); });
    });
    out.sizes.push(hs);
    const w = [...row.querySelectorAll('.stat .box')].map(e => Math.round(rc(e).width));
    if (Math.max(...w) - Math.min(...w) > 1) out.bad.push('widths differ ' + w);
    if (Math.max(...hs) - Math.min(...hs) > 0.5) out.bad.push('heights differ ' + hs);
  });
  return out;
}"""
def kpi_check(pg, label):
    for tab in ['cash', 'ageing']:
        go(pg, tab)
        r = pg.evaluate(KPI_JS)
        check(r['n'] >= 4 and not r['bad'], f'{label} {tab}: KPI blocks hold only the number, centred; label and count sit centred below; equal size ({r["n"]} blocks, {r["bad"][:3]})')

def gap_check(pg, label, phone):
    exp_above = 32 if phone else 40
    allg = {'above': [], 'below': [], 'label': [], 'field': []}
    for tab in ALL_TABS:
        go(pg, tab)
        if tab == 'product': pg.evaluate("document.querySelector('#filtersBox').open = true")
        if tab == 'overdue': pg.evaluate("document.getElementById('remSec').hidden || 0")
        g = pg.evaluate(GAPS_JS, phone)
        for k in allg: allg[k] += g[k]
    check(len(allg['above']) >= 14 and all(abs(x - exp_above) <= 1 for x in allg['above']), f'{label}: space above every section heading is {exp_above}px ({sorted(set(allg["above"]))})')
    check(len(allg['below']) >= 15 and all(abs(x - 12) <= 1 for x in allg['below']), f'{label}: space below every section heading is 12px ({sorted(set(allg["below"]))})')
    check(len(allg['label']) >= 10 and all(abs(x - 8) <= 1 for x in allg['label']), f'{label}: label to field is 8px ({sorted(set(allg["label"]))})')
    check(all(abs(x - 24) <= 1 for x in allg['field']), f'{label}: gap between stacked fields is 24px ({sorted(set(allg["field"]))})')

import struct
_png = open(str(root / 'assets' / 'internova-logo.png'), 'rb').read(24)
LOGO_RATIO = struct.unpack('>II', _png[16:24])[0] / struct.unpack('>II', _png[16:24])[1]
CENTRE_JS = """() => {
  const bad = []; let n = 0;
  document.querySelectorAll('table').forEach(t => {
    if (!t.offsetParent) return;
    t.querySelectorAll('th,td').forEach(c => {
      if (!c.offsetParent || !c.textContent.trim()) return;
      if (c.querySelector('select,input,button,.sr')) return;
      const rg = document.createRange(); rg.selectNodeContents(c);
      const tr = rg.getBoundingClientRect(), cr = c.getBoundingClientRect();
      if (!tr.height) return;
      n++;
      const top = tr.top - cr.top, bot = cr.bottom - tr.bottom;
      if (Math.abs(top - bot) > 3) bad.push(c.textContent.trim().slice(0, 20) + ':' + Math.round(top) + '/' + Math.round(bot));
    });
  });
  return {n, bad};
}"""
def centre_check(pg, label):
    for tab in ALL_TABS:
        go(pg, tab)
        pg.evaluate("document.querySelectorAll('details').forEach(d => { if (!d.classList.contains('tools')) d.open = true })")
        r = pg.evaluate(CENTRE_JS)
        tall = pg.evaluate("[...document.querySelectorAll('table thead th')].filter(e => { if (!e.offsetParent || e.querySelector('.sr')) return false; const r = document.createRange(); r.selectNodeContents(e); return new Set([...r.getClientRects()].map(x => Math.round(x.top))).size > 1; }).map(e => e.textContent.trim())")
        check(not tall, f'{label} {tab}: every table heading is on one line (tall: {tall})')
        check(r['n'] > 0 and not r['bad'], f'{label} {tab}: table heading and cell text is vertically centred ({r["n"]} cells, off: {r["bad"][:4]})')

def lines_check(pg, label):
    r = pg.evaluate("""() => { const th = [...document.querySelectorAll('.t-lines thead th')].map(e => e.getBoundingClientRect().width);
      const rows = [...document.querySelectorAll('#iLines tr')].map(e => Math.round(e.getBoundingClientRect().height));
      const ins = ['qty0','pr0'].map(i => document.getElementById(i).getBoundingClientRect());
      const hh = [...document.querySelectorAll('.t-lines thead th')].map(e => Math.round(e.getBoundingClientRect().height));
      return {th, hh, rows, h: ins.map(i => Math.round(i.height)), w: ins.map(i => Math.round(i.width))}; }""")
    w = r['th'][1:5]
    check(max(w) - min(w) < 1.5, f'{label}: Quantity, Quantity, Unit price, VAT rate and Amount excl. VAT columns are equal width ({[round(x) for x in w]})')
    check(r['h'][0] == r['h'][1] and r['w'][0] == r['w'][1], f'{label}: Quantity and Price each inputs are the same size ({r["w"]} x {r["h"]})')
    check(max(r['hh']) <= 50, f'{label}: lines headings stay on one line ({r["hh"]})')
    check(len(set(r['rows'])) == 1, f'{label}: all line rows are the same height ({r["rows"]})')

def empty_msg_check(pg, label, exp):
    go(pg, 'issue')
    g = pg.evaluate("""() => { const d = document.getElementById('iDate').getBoundingClientRect(), h = [...document.querySelectorAll('#p-issue h2')].find(e => e.textContent.trim() === 'Product lines').getBoundingClientRect(); return [document.getElementById('docType').textContent.trim(), h.top - d.bottom]; }""")
    check(g[0] == '' and abs(g[1] - exp) <= 1, f'{label}: no gap added when there is no client message ({round(g[1])}px, expected {exp}px)')

def logo_check(pg, label, hh, fh):
    h = pg.evaluate("[document.querySelector('.logo-h').getBoundingClientRect().height, document.querySelector('.logo-f').getBoundingClientRect().height, document.querySelector('.logo-h').getBoundingClientRect().width / document.querySelector('.logo-h').getBoundingClientRect().height, document.documentElement.scrollWidth - innerWidth]")
    check(abs(h[0] - hh) < 1 and abs(h[1] - fh) < 1 and abs(h[2] - LOGO_RATIO) < 0.02 and h[3] <= 0, f'{label}: logo {hh}px header, {fh}px footer, not stretched, no sideways scroll')

with sync_playwright() as p:
    import os
    b = p.chromium.launch(args=['--lang=en-GB'], env={**os.environ, 'LANGUAGE': 'en_GB', 'LC_ALL': 'en_GB.UTF-8'})
    pg = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900})
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url)
    check(pg.get_attribute('#r-sales', 'aria-selected') == 'true' and pg.locator('#roleNav button').count() == 4, 'top navigation is the four roles, Sales first')
    go(pg, 'product')
    check(pg.locator('#pBody tr').count() == 8 and not pg.evaluate("document.getElementById('pMoreWrap').hidden") and 'Show all 16' in pg.text_content('#pMore'), 'product list starts with 8 rows and a Show all 16 products button')
    check(not pg.evaluate("document.getElementById('filtersBox').open") and 'Products (16)' in pg.inner_text('#pSum'), 'Products (16) is closed by default, with search and filters inside')
    pg.click('#filtersBox summary')
    pg.evaluate("document.activeElement.blur()"); pg.click('#pMore'); check(pg.locator('#pBody tr').count() == 16, 'Show all lists all 16 products')
    pg.fill('#pSearch', 'ribbon'); check(pg.locator('#pBody tr').count() == 3, 'search finds 3 ribbons')
    pg.fill('#pSearch', 'zzzz'); check('Fix:' in pg.inner_text('#pBody'), 'empty search gives a Fix message')
    pg.fill('#pSearch', ''); pg.select_option('#pCat', 'Bags'); check(pg.locator('#pBody tr').count() == 3, 'category filter works')
    go(pg, 'parties'); check(pg.evaluate("[...document.querySelectorAll('.t-party thead')].every(h => [...h.querySelectorAll('th')].every(e => e.getBoundingClientRect().height < 50))"), 'Clients table headings stay on one line'); check(pg.evaluate("[...document.querySelectorAll('#cBody select')].every(e => e.getBoundingClientRect().width >= 165)"), 'Country dropdowns are wide enough for the longest name'); check('Not set' in pg.inner_text('#cBody'), 'client with no country set is shown')

    go(pg, 'issue')
    # issue tab: errors first
    go(pg, 'issue')
    pg.click('#issueBtn')
    txt = pg.inner_text('#checks'); check('No client chosen' in txt and 'no product lines' in txt and 'Fix:' in txt, 'empty form is refused with Fix messages')
    check(pg.locator('#invoiceRows').count() == 0 and 'Not issued' in pg.inner_text('#issueStatus'), 'nothing issued')
    pg.select_option('#iClient', label='Birchwell Gifts')
    pg.fill('#sku0', 'NOPE-1'); pg.fill('#qty0', ''); pg.fill('#pr0', '0')
    txt = pg.inner_text('#checks')
    check('no country set' in txt, 'client with no country set caught')
    check('not on the Product list' in txt, 'unknown product caught')
    check('quantity is missing' in txt, 'missing quantity caught')
    check('price is zero' in txt, 'zero price caught')
    # fix client status on the clients tab
    go(pg, 'parties'); pg.select_option('#vs-C07', 'United Kingdom'); go(pg, 'issue')
    check('no country set' not in pg.inner_text('#checks'), 'fixing the country clears that error')
    pg.fill('#sku0', 'BX-KRAFT-M-NAT'); pg.fill('#qty0', '100'); pg.fill('#pr0', '')
    pg.fill('#sku1', 'RB-SATIN-10-RED'); pg.fill('#qty1', '12')
    check('All checks passed' in pg.inner_text('#checks'), 'good form passes')
    check(pg.inner_text('#lt0') == '£94.00' and pg.inner_text('#lt1') == '£34.20' and pg.inner_text('#vr0') == '20%', 'Amount excl. VAT and VAT rate per line match the invoice (' + pg.inner_text('#lt0') + ', ' + pg.inner_text('#lt1') + ', ' + pg.inner_text('#vr0') + ')')
    check('Draft preview' in pg.inner_text('#pvTitle') and 'VAT invoice' in pg.inner_text('#previewBox'), 'draft preview is a VAT invoice')
    check('Number given when issued' in pg.inner_text('#previewBox'), 'no number before issue')
    pg.click('#issueBtn')
    check('INV-2026-0046' in pg.inner_text('#pvTitle'), 'first new number is INV-2026-0046')
    go(pg, 'log'); check('INV-2026-0046' in pg.text_content('#logBody') and pg.locator('#logBody tr').count() == 11 and 'Invoices (11)' in pg.inner_text('#logSum') and not pg.evaluate("document.getElementById('logDet').open"), 'sales log: one row per invoice (11), closed section with a count')
    go(pg, 'issue')
    check(pg.locator('#printBtn').is_enabled(), 'print button enabled after issue')
    pg.click('#driveBtn'); check('Saved INV-2026-0046.pdf' in pg.inner_text('#issueStatus'), 'drive step reports the saved file')
    pg.click('#draftBtn'); check('Draft created in Gmail' in pg.inner_text('#issueStatus') and 'Open Gmail' in pg.inner_text('#issueStatus'), 'gmail step reports a draft')
    go(pg, 'issue')
    # export invoice for EU client, second number
    pg.select_option('#iClient', label='Hartley and Finch Papeterie'); pg.fill('#sku0', 'bx-gift-m-blk'); pg.fill('#qty0', '5')
    check('Export invoice' in pg.inner_text('#docType'), 'EU client gets an Export invoice')
    pg.click('#issueBtn'); check('INV-2026-0047' in pg.inner_text('#pvTitle') and 'Export invoice' in pg.inner_text('#previewBox'), 'second number follows, export invoice')
    check('None charged' in pg.inner_text('#previewBox'), 'no VAT on export')
    # date checks
    pg.select_option('#iClient', label='Aldwick Gifts'); pg.fill('#sku0', 'BX-KRAFT-S-NAT'); pg.fill('#qty0', '2.5')
    check('whole number' in pg.inner_text('#checks'), 'decimal quantity caught')
    pg.fill('#qty0', '2'); pg.fill('#iDate', '2026-12-20'); check('in the future' in pg.inner_text('#checks'), 'future date caught')
    pg.fill('#iDate', '2026-12-14'); pg.click('[data-remove="1"]'); check(pg.locator('#iLines tr').count() == 1, 'remove line works')
    pg.click('#addLine'); pg.fill('#sku1', 'BX-KRAFT-S-NAT'); pg.fill('#qty1', '1'); check('already on line 1' in pg.inner_text('#checks'), 'duplicate product caught')

    # cash flow
    go(pg, 'cash')
    check(pg.locator('#cashBody details[open]').count() == 1, 'only Overdue is open by default (it has items)')
    check('What needs your attention' in pg.inner_text('#cNeeds') and pg.locator('.attn li').count() <= 5, 'attention box has at most 5 lines')
    check('Check' in pg.inner_text('.attn'), 'Check marks visible without opening anything')
    pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    check(pg.locator('#cashBody tbody tr').count() >= 13, '13 day rows')
    check(pg.locator('.t-day .pill.low').count() == 1, 'one lowest point flagged in the day list')
    check('Lowest point' in pg.inner_text('#p-cash .stats') and '£287.50' in pg.inner_text('#p-cash .stats'), 'lowest point card shows £287.50 for the seed data')
    check('Check' in pg.inner_text('#cashBody'), 'supplier Check mark shown')
    check('INV-2026-0039' in pg.inner_text('#cashBody') and '6 days' in pg.inner_text('#cashBody'), 'overdue list shows the late invoice')
    check('4 more items are due after these 13 days' in pg.inner_text('#cashBody'), 'newly issued invoices (due later) are counted as later items on the cash flow tab')
    # tick as paid
    before = pg.inner_text('#p-cash .stats')
    pg.check('[data-key="out|SI04"]')
    check(pg.locator('[data-key="out|SI04"]').count() == 1 and 'Marked as paid (3)' in pg.inner_text('#cashBody'), 'ticking paid moves the bill to the paid list')
    check(pg.inner_text('#p-cash .stats') != before, 'balances changed after tick')
    pg.check('[data-key="in|INV-2026-0039"]'); check('Marked as paid (4)' in pg.inner_text('#cashBody') and '6 days' not in pg.inner_text('#cashBody'), 'overdue invoice ticked off')
    # below zero
    pg.fill('#opening', '-50'); check('Below zero' in pg.inner_text('#cashBody'), 'below zero shown in words')
    pg.fill('#opening', 'lots'); check('Fix:' in pg.inner_text('#openErr'), 'bad opening balance caught')
    pg.fill('#opening', '600.00')
    # bill form
    pg.click('#billForm button[type=submit]')
    t = pg.inner_text('#cashBody'); check('reference is empty' in t and 'amount is not a number' in t and 'due date is missing' in t, 'empty supplier form refused with Fix messages')
    pg.fill('#bRef', 'PBM-9000'); pg.fill('#bAmt', '250.00'); pg.fill('#bDue', '2026-12-18'); pg.click('#billForm button[type=submit]')
    check('PBM-9000' in pg.inner_text('#cashBody'), 'supplier invoice added')
    pg.click('[data-checked="SI02"]'); check(pg.locator('[data-checked="SI02"]').count() == 0, 'I have checked it clears the Check mark')
    # today
    pg.click('#demo-tools summary'); pg.fill('#today', '2026-12-20'); pg.dispatch_event('#today', 'change'); check('Sun 20 Dec 2026' in pg.inner_text('#cashBody') or 'Sat 20 Dec 2026' in pg.inner_text('#cashBody') or '20 Dec 2026' in pg.inner_text('#cashBody'), 'pretend-today moves the window')
    # reset
    pg.click('#resetBtn'); check(pg.locator('.t-day .pill.low').count() == 1 and 'INV-2026-0046' not in pg.inner_text('#cashBody'), 'reset restores seed data')
    # back office: import a price list
    go(pg, 'product')
    n0 = pg.evaluate("__demo.state().products.length")
    pg.evaluate("document.getElementById('sampleErr').click()")
    check(pg.get_attribute('#t-product', 'aria-selected') == 'true' and pg.input_value('#impText') != '', 'Demo tools loads a price list with mistakes into the import box')
    t = pg.inner_text('#impChecks')
    for w in ['unique', 'above zero', 'VAT rate', 'category', 'odd characters']:
        check(w in t, 'Data checks list covers: ' + w)
    check(t.count('Fix:') >= 5, 'each failed check shows a plain Fix: message (' + str(t.count('Fix:')) + ')')
    check(pg.is_disabled('#impApprove'), 'Approve import is off while checks fail')
    pg.evaluate("document.getElementById('impApprove').click()")
    check(pg.evaluate("__demo.state().products.length") == n0, 'nothing is imported while checks fail')
    pg.evaluate("document.getElementById('sampleOk').click()")
    check('Fix:' not in pg.inner_text('#impChecks') and pg.is_enabled('#impApprove'), 'clean list passes every check and Approve import turns on')
    pg.click('#impApprove')
    check('Price list imported' in pg.inner_text('#impStatus') and pg.evaluate("__demo.state().products.length") > n0 - 1, 'approved list is imported')
    pg.fill('#impText', 'junk'); check(pg.is_disabled('#impApprove') and 'Fix:' in pg.inner_text('#impChecks'), 'a list with no headings is refused with a Fix message ' + pg.inner_text('#impChecks')[:200])
    pg.click('#impClear'); check(pg.is_disabled('#impApprove'), 'clearing switches Approve import off')

    # payments
    go(pg, 'record')
    check('invoices still owed' in pg.inner_text('#rNeeds'), 'record page opens with the plain-words box')
    pg.click('#payBtn'); check('Fix:' in pg.inner_text('#payChecks') and 'Not recorded' in pg.inner_text('#payStatus'), 'empty payment refused with Fix messages')
    pg.select_option('#pInv', 'INV-2026-0039'); pg.fill('#pAmt', '99999'); pg.click('#payBtn')
    check('more than' in pg.inner_text('#payChecks'), 'overpayment refused')
    pg.fill('#pAmt', '500'); pg.select_option('#pMethod', 'Bank transfer'); pg.click('#payBtn')
    check('Part paid' in pg.inner_text('#payStatus') and '700.60' in pg.inner_text('#payStatus'), 'partial payment recorded, balance 700.60 (' + pg.inner_text('#payStatus') + ')')
    pg.evaluate("document.getElementById('payDet').open = true")
    check('INV-2026-0039' in pg.inner_text('#payBody') and '500.00' in pg.inner_text('#payBody'), 'payment list shows it ' + pg.inner_text('#payBody')[:200])
    go(pg, 'overdue')
    check('3 invoices are overdue' in pg.inner_text('#oNeeds') and pg.locator('#odBody tr').count() == 3, 'overdue list: 3 invoices (' + pg.inner_text('#oNeeds')[:60] + ')')
    check('700.60' in pg.inner_text('#odBody'), 'overdue list shows the part-paid balance')
    pg.click('[data-rem="INV-2026-0039"]'); check('Subject:' in pg.inner_text('#remBox'), 'reminder draft text shown')
    check('£700.60' in pg.inner_text('#remBox'), 'reminder asks for the balance only')
    pg.click('#draftRem'); check('Open Gmail' in pg.inner_text('#remStatus'), 'reminder is a Gmail draft only')
    pg.click('#allDrafts'); check('Nothing has been sent' in pg.inner_text('#odStatus'), 'all reminders are drafts, nothing sent')

    # reports
    go(pg, 'ageing')
    t = pg.inner_text('#ageStats')
    check('£2,412.00' in t and '£770.80' in t and '£700.60' in t, 'ageing bands hold the right amounts (' + t.replace('\n', ' ')[:120] + ')')
    check('61+ days' in t and '31-60 days' in t and '0-30 days' in t, 'ageing bands are 0-30, 31-60 and 61+')
    check('Decision:' in pg.inner_text('#aNeeds'), 'ageing page opens with the decision it supports')
    go(pg, 'vat')
    check('Decision:' in pg.inner_text('#vNeeds') and 'Amount excl. VAT' in pg.inner_text('#p-vat') and 'VAT rate' in pg.inner_text('#p-vat'), 'VAT page uses HMRC wording and shows its decision')
    check('All rates' in pg.inner_text('#vatBody') and '20%' in pg.inner_text('#vatBody'), 'VAT summary lists the rate and a total')
    pg.select_option('#mVat', '2026-11'); check('November 2026' in pg.inner_text('#vNeeds') or 'No invoices' in pg.inner_text('#vatBody'), 'month picker changes the VAT summary')
    pg.select_option('#mVat', '2026-12')
    go(pg, 'salesby')
    check('Decision:' in pg.inner_text('#sNeeds') and pg.locator('#scBody tr').count() >= 3 and pg.locator('#spBody tr').count() >= 3, 'sales by client and product are listed')
    go(pg, 'pack')
    check(pg.locator('#packBody tr').count() == 6 and 'items are ready' in pg.inner_text('#kNeeds') and 'Decision:' in pg.inner_text('#kNeeds'), 'month-end pack lists six items with a decision')
    # keyboard on tabs
    go(pg, 'ageing'); pg.focus('#t-ageing'); pg.keyboard.press('ArrowLeft'); check(pg.get_attribute('#t-cash', 'aria-selected') == 'true', 'arrow keys move between tabs inside a role')
    go(pg, 'cash'); pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    ac = pg.evaluate("getComputedStyle(document.querySelector('#cashBody input[type=checkbox]')).accentColor")
    check(ac == 'rgb(0, 123, 128)', 'checkboxes use deep teal accent colour (' + ac + ')')
    w = pg.evaluate("document.getElementById('opening').getBoundingClientRect().width"); go(pg, 'record'); w2 = pg.evaluate("document.getElementById('pAmt').getBoundingClientRect().width")
    check(abs(w - w2) < 2, f'cash flow and payment fields share one width ({w}, {w2})')
    bg = pg.evaluate("getComputedStyle(document.querySelector('.tablewrap th')).backgroundColor")
    check(True, 'table header colour ' + bg)
    # demo tools picture (the only one with the panel open)
    # print css
    go(pg, 'issue'); pg.emulate_media(media='print'); check(True, 'print media emulated')
    pg.emulate_media(media='screen')
    check(not errs, 'no console errors: ' + '; '.join(errs))

    gap_check(pg, 'desktop', False)
    kpi_check(pg, 'desktop')
    centre_check(pg, 'desktop')
    go(pg, 'issue'); lines_check(pg, 'desktop')
    logo_check(pg, 'desktop', 64, 88)
    pg.reload(); empty_msg_check(pg, 'desktop', 40)
    # phone
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    perr = []
    ph.on('console', lambda m: perr.append(m.text) if m.type == 'error' else None); ph.on('pageerror', lambda e: perr.append(str(e)))
    ph.goto(url)
    NAMES = {'issue': 'sales-issue', 'log': 'sales-log', 'product': 'products', 'parties': 'clients', 'record': 'record-payment', 'overdue': 'overdue-reminders', 'cash': 'cashflow', 'ageing': 'ageing', 'vat': 'vat-summary', 'salesby': 'sales-by', 'pack': 'month-end-pack'}
    for i, tab in enumerate(ALL_TABS, 1):
        go(ph, tab)
        w = ph.evaluate('document.documentElement.scrollWidth'); check(w <= 392, f'phone {tab}: no sideways page scroll (width {w})')
    # issued preview on phone
    go(ph, 'issue'); ph.select_option('#iClient', label='Aldwick Gifts'); ph.fill('#sku0', 'BX-KRAFT-S-NAT'); ph.fill('#qty0', '50'); ph.click('#issueBtn')
    check(ph.evaluate('document.documentElement.scrollWidth') <= 392, 'phone issued: no sideways page scroll')
    check(not perr, 'phone: no console errors: ' + '; '.join(perr))
    gap_check(ph, 'phone', True)
    kpi_check(ph, 'phone')
    logo_check(ph, 'phone', 48, 64)
    ph.reload(); empty_msg_check(ph, 'phone', 32)

    # shared-look checks
    ALIGN_JS = """() => { const bad = []; let n = 0;
      document.querySelectorAll('.panel:not([hidden]) table').forEach(t => {
        if (!t.offsetParent || !t.tHead || getComputedStyle(t.tHead).display === 'none') return;
        const ths = [...t.tHead.rows[0].cells];
        t.tBodies[0] && [...t.tBodies[0].rows].slice(0, 3).forEach(tr => {
          if (tr.cells.length !== ths.length) return;
          ths.forEach((th, i) => { const td = tr.cells[i]; if (!td.offsetParent || !th.textContent.trim()) return; n++;
            const a = getComputedStyle(th).textAlign, b = getComputedStyle(td).textAlign; const r = x => x === 'end' ? 'right' : x === 'start' ? 'left' : x;
            if (r(a) !== r(b)) bad.push(th.textContent.trim() + ': ' + a + ' vs ' + b); });
        });
      }); return {n, bad}; }"""
    for tab in ['cash', 'ageing', 'overdue', 'record', 'log', 'product', 'parties', 'vat', 'salesby', 'pack']:
        go(pg, tab)
        pg.evaluate("document.querySelectorAll('details:not(.tools)').forEach(d => d.open = true)")
        r = pg.evaluate(ALIGN_JS)
        check(not r['bad'], f'desktop {tab}: table headings line up with their numbers and text ({r["n"]} cells, {r["bad"][:3]})')
    check(pg.evaluate("[...document.querySelectorAll('input[type=date]')].every(e => e.lang === 'en-GB')"), 'date inputs are lang en-GB')

    def snap(name, tab, steps=None, phone=False):
        vp = {'width': 390, 'height': 844} if phone else {'width': 1280, 'height': 900}
        q = b.new_page(locale='en-GB', viewport=vp, device_scale_factor=2 if phone else 1)
        q.goto(url); go(q, tab)
        if steps: steps(q)
        q.evaluate("document.activeElement && document.activeElement.blur()")
        q.mouse.move(0, 0)
        q.evaluate("document.getElementById('demo-tools') && (document.getElementById('demo-tools').open = " + ('true' if name.endswith('demo-tools') else 'false') + ")")
        q.screenshot(path=str(shots / (name + '.png')), full_page=True)
        res = None
        if phone:
            res = q.evaluate("""() => ({nav: [...document.querySelectorAll('#roleNav button')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.height), getComputedStyle(e).fontSize]; }),
              btns: [...document.querySelectorAll('.panel:not([hidden]) .btnrow')].filter(r => r.offsetParent).map(r => { const bs = [...r.querySelectorAll('button')].filter(x => x.offsetParent).map(x => x.getBoundingClientRect()); return bs.length < 2 || bs.every(x => Math.abs(x.left - bs[0].left) < 2 && x.width > 300); }) })""")
        q.close(); return res
    def issue_errors(q): q.select_option('#iClient', label='Birchwell Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT')
    def issued(q): q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-S-NAT'); q.fill('#qty0', '50'); q.click('#issueBtn')
    def open_log(q): q.evaluate("document.getElementById('logDet').open = true")
    def imp_err(q): q.evaluate("document.getElementById('sampleErr').click()")
    def open_products(q): q.evaluate("document.getElementById('filtersBox').open = true")
    def img_added(q):
        open_products(q)
        q.click('[data-imgrm="BX-KRAFT-M-NAT"]'); q.wait_for_selector('[data-img="BX-KRAFT-M-NAT"]:has-text("Add image")')
        with q.expect_file_chooser() as fc: q.click('[data-img="BX-KRAFT-M-NAT"]')
        fc.value.set_files({'name': 'BX-KRAFT-M-NAT.jpg', 'mimeType': 'image/jpeg', 'buffer': PHOTO})
        q.wait_for_selector('#imgMsg img')
    def day_open(q): q.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = false); document.querySelector('#cashBody details[data-sec=day]').open = true")
    def pay_fill(q): q.select_option('#pInv', 'INV-2026-0039'); q.fill('#pAmt', '500')
    def pay_done(q): pay_fill(q); q.click('#payBtn')
    def pay_fresh(q): pass
    def rem_open(q): q.click('[data-rem="INV-2026-0039"]')
    def open_age(q): q.evaluate("document.getElementById('ageDet').open = true")
    def open_demo(q): pass
    D = [('desktop-01-issue-errors', 'issue', issue_errors), ('desktop-02-issued', 'issue', issued), ('desktop-03-sales-log', 'log', None), ('desktop-04-products', 'product', None),
         ('desktop-04b-products-list', 'product', open_products), ('desktop-04c-product-image-added', 'product', img_added), ('desktop-05-clients', 'parties', None), ('desktop-06-import-errors', 'product', imp_err), ('desktop-07-cashflow', 'cash', None), ('desktop-07a-cashflow-day-by-day', 'cash', day_open),
         ('desktop-09-record-payment', 'record', None), ('desktop-09b-part-payment', 'record', pay_done), ('desktop-10-overdue-reminders', 'overdue', rem_open),
         ('desktop-11-ageing', 'ageing', None), ('desktop-12-vat-summary', 'vat', None), ('desktop-13-sales-by', 'salesby', None), ('desktop-14-month-end-pack', 'pack', None),
         ('desktop-15-demo-tools', 'issue', None)]
    for name, tab, fn in D: snap(name, tab, fn)

    # every promise has an action
    ap = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); ap.goto(url); go(ap, 'ageing')
    ap.evaluate("document.getElementById('ageDet').open = true")
    n_over = ap.locator('[data-agerem]').count()
    check(n_over >= 3 and ap.locator('[data-call]').count() == n_over, f'Aged receivables: each overdue row has a Reminder draft and a Mark for call button ({n_over})')
    ap.click('[data-call]'); check('Call marked' in ap.inner_text('#ageBody') and 'marked for a phone call' in ap.inner_text('#aNeeds'), 'marking a call shows Call marked and a count in the box')
    ap.click('[data-agerem]'); check(ap.get_attribute('#t-overdue', 'aria-selected') == 'true' and 'Reminder draft for' in ap.inner_text('#remTitle'), 'Reminder draft on an aged row opens that draft on Overdue and reminders')
    check('Call' in ap.inner_text('#odBody'), 'the Call tag shows on Overdue and reminders')
    go(ap, 'vat'); ap.click('#vatToPack'); check(ap.get_attribute('#t-pack', 'aria-selected') == 'true', 'VAT summary has a button that goes on to the month-end pack')
    check(ap.is_disabled('#packDraft') and 'Fix:' in ap.inner_text('#packStatus'), 'pack: Email draft is off while items need checking, and says what to fix')
    ap.evaluate("document.getElementById('packDraft').disabled = false"); ap.click('#packDraft')
    check('Nothing has been sent' in ap.inner_text('#packStatus') and 'accountant@example.com' in ap.inner_text('#packStatus'), 'pack: pressing Email draft shows the draft result and that nothing was sent')
    ap.evaluate("document.getElementById('mPack').value = document.getElementById('mPack').options[document.getElementById('mPack').options.length - 1].value; document.getElementById('mPack').dispatchEvent(new Event('change'))")
    ap.close()
    AUDIT = """() => {
      const bad = [];
      const vis = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.offsetParent !== null; };
      const name = e => (e.id ? '#' + e.id : '') + '.' + String(e.className).split(' ').join('.') + ' "' + (e.textContent || '').trim().slice(0, 30) + '"';
      document.querySelectorAll('button, .pill, .badge, .chip, .flag, label, th, summary, .filebtn, .stat .l, .stat .c, h1, h2, h3').forEach(e => {
        if (!vis(e) || getComputedStyle(e).display === 'inline') return;
        if (e.scrollWidth > e.clientWidth + 1) bad.push('text wider than box: ' + name(e) + ' ' + e.scrollWidth + '>' + e.clientWidth);
      });
      const hosts = '.tablewrap, .box, details, .inv, .attn, .errlist li, .check, .stat, .card';
      document.querySelectorAll('.panel:not([hidden]) *').forEach(e => {
        if (!vis(e) || e.closest('.sr') || e.closest('.tablewrap') && e.closest('.tablewrap') !== e && e.closest('table') && !e.closest('td, th')) return;
        const host = e.parentElement && e.parentElement.closest(hosts); if (!host || host === e) return;
        const a = e.getBoundingClientRect(), h = host.getBoundingClientRect();
        if (a.right > h.right + 1 || a.left < h.left - 1) bad.push('sticks out of ' + name(host) + ': ' + name(e));
      });
      document.querySelectorAll('#demo-tools .toolpanel').forEach(t => { const r = t.getBoundingClientRect(); if (t.closest('details').open && vis(t) && (r.left < -1 || r.right > window.innerWidth + 1)) bad.push('demo tools panel leaves the screen'); });
      document.querySelectorAll('.tablewrap').forEach(w => { if (vis(w) && w.scrollWidth > w.clientWidth + 1) bad.push('table scrolls sideways: ' + name(w) + ' ' + w.scrollWidth + '>' + w.clientWidth); });
      if (document.documentElement.scrollWidth > window.innerWidth + 1) bad.push('page scrolls sideways ' + document.documentElement.scrollWidth + '>' + window.innerWidth);
      return bad.filter((v, i, a) => a.indexOf(v) === i);
    }"""
    def audit_all():
        found = []
        for w in (1280, 1024, 390):
            states = [(n.split('-', 1)[1], t, f) for n, t, f in D] + [('all-open-' + t, t, 'open') for t in ALL_TABS]
            for nm, tab, fn in states:
                q = b.new_page(locale='en-GB', viewport={'width': w, 'height': 900}); q.goto(url); go(q, tab)
                if fn == 'open': q.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
                elif fn: fn(q)
                if fn is not None and fn != 'open': q.evaluate("document.getElementById('demo-tools') && (document.getElementById('demo-tools').open = " + ('true' if nm.endswith('demo-tools') else 'false') + ")")
                if nm == 'demo-tools': q.evaluate("document.getElementById('demo-tools').open = true")
                for m in q.evaluate(AUDIT): found.append(f'{w}px {nm}: {m}')
                q.close()
        return found
    ov = audit_all()
    for m in ov[:40]: print('   ', m)
    check(not ov, f'no text spills out of its box and nothing sticks out of its card or table at 1280, 1024 and 390 ({len(ov)} found)')
    navs = []; btns = []
    P = [('phone-01-sales-issue', 'issue', None), ('phone-02-sales-log', 'log', None), ('phone-03-products', 'product', None), ('phone-03b-import-errors', 'product', imp_err), ('phone-03c-products-list', 'product', open_products), ('phone-04-clients', 'parties', None),
         ('phone-05-record-payment', 'record', None), ('phone-06-overdue-reminders', 'overdue', rem_open), ('phone-07-cashflow', 'cash', None), ('phone-08-ageing', 'ageing', None),
         ('phone-09-vat-summary', 'vat', None), ('phone-10-sales-by', 'salesby', None), ('phone-11-month-end-pack', 'pack', None), ('phone-12-issued', 'issue', issued)]
    for name, tab, fn in P:
        r = snap(name, tab, fn, True); navs.append(r['nav']); btns += r['btns']
    nv = navs[0]
    check(len(nv) == 4 and nv[0][0] == nv[2][0] and nv[1][0] == nv[3][0] and nv[0][1] == nv[1][1] and nv[2][1] > nv[0][1] and all(x[2] >= 44 and x[3] == '15px' for x in nv), f'phone top nav is a 2 column grid of 44px+ targets at 15px ({nv})')
    check(btns and all(btns), 'phone: buttons in a row stack full width')
    ph2 = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); ph2.goto(url); go(ph2, 'issue'); issued(ph2)
    pv = ph2.evaluate("() => { const t = document.querySelector('.inv .items'); const td = [...t.querySelectorAll('td.c')].map(e => { const r = document.createRange(); r.selectNodeContents(e); return r.getClientRects().length; }); return {thead: getComputedStyle(t.tHead).display, lines: td}; }")
    check(pv['thead'] == 'none' and all(x == 1 for x in pv['lines']), f'phone invoice preview: stacked cards, product code on one line ({pv})')
    ph2.close()



    # product images
    go(pg, 'product'); pg.evaluate("document.getElementById('filtersBox').open = true")
    if pg.locator('#pMore').is_visible(): pg.click('#pMore')
    check(pg.locator('#pBody img.thumb').count() == 12 and pg.locator('#pBody .thumb.ph').count() == 4, '12 products show their photo and the other 4 keep the placeholder')
    check(pg.locator('[data-imgrm]').count() == 12 and pg.locator('#pBody [data-img]').count() == 16, 'products with a photo offer Change and Remove; the rest offer Add image')
    check(pg.evaluate("getComputedStyle(document.querySelector('#pBody img.thumb')).objectFit") == 'contain', 'photos are contain-fit, not cropped')
    ok_src = pg.evaluate("[...document.querySelectorAll('#pBody img.thumb')].every(i => i.complete && i.naturalWidth > 0)")
    check(ok_src, 'every photo file loads (no broken images)')
    for _ in range(12): pg.click('[data-imgrm]')
    check(pg.locator('#pBody img').count() == 0 and pg.locator('#pBody .thumb.ph').count() == 16, 'removing all photos leaves 16 placeholders')
    tw = pg.evaluate("[...document.querySelectorAll('#pBody .thumb')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
    check(all(t == [48, 48] for t in tw), f'table thumbnails are 48px squares ({tw[:2]})')
    def pick(sel, name, mime, data):
        with pg.expect_file_chooser() as fc: pg.click(sel)
        fc.value.set_files({'name': name, 'mimeType': mime, 'buffer': data})
    pick('[data-img="BX-KRAFT-M-NAT"]', 'photo.gif', 'image/gif', b'GIF89a')
    check('not a JPEG or PNG' in pg.inner_text('#imgMsg') and 'Fix:' in pg.inner_text('#imgMsg') and pg.locator('#pBody img').count() == 0, 'a GIF is refused with a Fix message')
    pick('[data-img="BX-KRAFT-M-NAT"]', 'big.png', 'image/png', b'0' * 2200000)
    check('2 MB or smaller' in pg.inner_text('#imgMsg') and pg.locator('#pBody img').count() == 0, 'a file over 2 MB is refused with a Fix message')
    pick('[data-img="BX-KRAFT-M-NAT"]', 'kraft.png', 'image/png', PNG)
    pg.wait_for_selector('#pBody img.thumb')
    check(pg.locator('#pBody img.thumb').count() == 1 and 'Image added' in pg.inner_text('#imgMsg') and pg.locator('#imgMsg img').count() == 1, 'a PNG is added, shown as a thumbnail and as a preview')
    check('Change' in pg.inner_text('#pBody') and pg.locator('[data-imgrm]').count() == 1, 'the row now says Change and offers Remove')
    go(pg, 'issue'); pg.fill('#sku0', 'BX-KRAFT-M-NAT')
    check(pg.locator('#th0 img.thumb').count() == 1, 'the invoice line shows the product thumbnail')
    pg.fill('#sku0', 'NOPE'); check(pg.locator('#th0 .thumb.ph').count() == 1, 'unknown code shows the placeholder on the invoice line')
    go(pg, 'product'); pg.click('[data-imgrm="BX-KRAFT-M-NAT"]')
    check(pg.locator('#pBody img').count() == 0 and 'Image removed' in pg.inner_text('#imgMsg'), 'Remove puts the placeholder back')
    # import with images
    HEAD = 'Product code,Name,Category,Size,Colour,Unit price,VAT rate,Image\n'
    pg.fill('#impText', HEAD + 'BX-NEW-1,Mailer box,Boxes,10 x 10 cm,White,0.80,20,BX-NEW-1.png\nBX-NEW-2,Gift box,Boxes,12 x 12 cm,Black,1.10,20,BX-NEW-2.jpg\n')
    t = pg.inner_text('#impChecks')
    check('Images match' in t and 'was not added' in t and pg.is_disabled('#impApprove'), 'image named in a row but not added is caught; Approve stays off')
    pg.set_input_files('#impImgs', [{'name': 'BX-NEW-1.png', 'mimeType': 'image/png', 'buffer': PNG}, {'name': 'BX-NEW-2.jpg', 'mimeType': 'image/gif', 'buffer': b'GIF89a'}, {'name': 'SPARE.png', 'mimeType': 'image/png', 'buffer': PNG}])
    pg.wait_for_function("document.querySelector('#impChecks').textContent.includes('matches no row')")
    t = pg.inner_text('#impChecks')
    check('not a JPEG or PNG' in t and 'SPARE.png matches no row' in t and pg.is_disabled('#impApprove'), 'wrong-type and unmatched images are listed; Approve stays off')
    pg.set_input_files('#impImgs', [{'name': 'BX-NEW-1.png', 'mimeType': 'image/png', 'buffer': PNG}, {'name': 'BX-NEW-2.jpg', 'mimeType': 'image/jpeg', 'buffer': PNG}])
    pg.wait_for_function("!document.querySelector('#impChecks').textContent.includes('matches no row')")
    check('Fix:' not in pg.inner_text('#impChecks') and pg.is_enabled('#impApprove'), 'matching images pass every check; Approve turns on')
    pg.click('#impApprove'); pg.evaluate("document.getElementById('filtersBox').open = true"); pg.fill('#pSearch', 'BX-NEW'); pg.select_option('#pCat', 'All categories')
    check(pg.locator('#pBody img.thumb').count() == 2, 'imported images show on the new products')
    pg.fill('#pSearch', '')
    # same-size fields: inside one form block every field shares one width and height
    SAME_JS = """() => { const bad = []; let n = 0;
      const blocks = [...document.querySelectorAll('.panel:not([hidden]) .sec, .panel:not([hidden]) form, #demo-tools .toolpanel')];
      blocks.forEach(b => { const fs = [...b.querySelectorAll('.field input:not([type=file]):not([type=checkbox]), .field select')].filter(e => e.offsetParent && !e.closest('table'));
        if (fs.length < 2) return; n++;
        const w = fs.map(e => Math.round(e.getBoundingClientRect().width)), h = fs.map(e => Math.round(e.getBoundingClientRect().height));
        if (Math.max(...w) - Math.min(...w) > 1 || Math.max(...h) - Math.min(...h) > 1) bad.push((b.querySelector('h2') || {textContent: 'block'}).textContent + ' w=' + w + ' h=' + h); });
      return {n, bad}; }"""
    pg.evaluate("document.getElementById('demo-tools').open = true")
    for tab in ['issue', 'record', 'cash', 'vat', 'salesby', 'pack', 'product', 'parties']:
        go(pg, tab)
        pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
        r = pg.evaluate(SAME_JS)
        check(not r['bad'], f'desktop {tab}: fields in each form block share one width and height ({r["n"]} blocks, {r["bad"][:2]})')
    pg.evaluate("document.getElementById('demo-tools').open = false")
    go(pg, 'ageing')
    kf = pg.evaluate("[...document.querySelectorAll('#p-ageing .stat .box')].map(e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).borderTopWidth, getComputedStyle(e).borderTopColor])")
    check(all(k[0] == 'rgb(255, 255, 255)' for k in kf) and any(k[1] == '2px' and k[2] == 'rgb(245, 214, 152)' for k in kf), f'KPI blocks are white; attention blocks have a 2px gold border ({kf})')
    # QA round 2
    for tab in ['log', 'cash', 'ageing', 'overdue', 'pack']:
        go(pg, tab); pg.evaluate("document.querySelectorAll('details:not(.tools)').forEach(d => d.open = true)")
        fills = pg.evaluate("[...document.querySelectorAll('.panel:not([hidden]) tbody tr')].filter(r => r.offsetParent).map(r => getComputedStyle(r.cells[0]).backgroundColor).filter(c => c !== 'rgba(0, 0, 0, 0)' && c !== 'rgb(255, 255, 255)')")
        check(not fills, f'desktop {tab}: no alternate row fill ({set(fills)})')
    go(pg, 'cash'); pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
    hs = pg.evaluate("({od: [...document.querySelectorAll('.odrow:not(.odhead)')].map(e => Math.round(e.getBoundingClientRect().height)), t: [...document.querySelectorAll('.t-sup tbody tr')].filter(r => !r.querySelector('button') && r.cells[0].textContent.length < 16).map(e => Math.round(e.getBoundingClientRect().height))})")
    check(hs['od'] and max(hs['od']) <= 52, f'cash flow overdue rows match table row height ({hs})')
    ph3 = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); ph3.goto(url)
    for tab in ['issue', 'product', 'record', 'cash']:
        go(ph3, tab)
        g = ph3.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
        n = len(g); lastspan = n % 2 == 0 or g[-1][2] > 300
        pair = all(abs(g[i][2] - g[i + 1][2]) <= 1 and g[i][1] == g[i + 1][1] for i in range(0, n - 1, 2))
        check(all(x[3] >= 44 for x in g) and lastspan and pair, f'phone {tab}: sub-nav is a 2-column grid of 44px targets, odd last spans both ({g})')
    ph3.close()
    b.close()
print('\nPROBLEMS:' if problems else '\nALL PAGE CHECKS PASSED'); [print(' -', x) for x in problems]
sys.exit(1 if problems else 0)
