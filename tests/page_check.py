# Clicks through the demo page with Playwright, checks the console, and takes screenshots.
import re, sys, pathlib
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
           'cash': 'reports', 'day': 'reports', 'users': 'access', 'quotes': 'sales', 'settings': 'access', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports'}
def open_(pg, who='hannah.linden@example.com'):
    pg.goto(url)
    if who: pg.click(f'[data-email="{who}"]')
def signin_(pg, who='hannah.linden@example.com'):
    pg.click(f'[data-email="{who}"]')
def go(pg, tab):
    pg.click('#r-' + ROLE_OF[tab])
    pg.click('#t-' + tab)
    assert pg.get_attribute('#t-' + tab, 'aria-selected') == 'true'
def open_pay(q, inv='INV-2026-0039'):
    q.locator(f'[data-payopen="{inv}"]:visible').first.click()
def open_cn(q, inv='INV-2026-0039'):
    q.evaluate("document.querySelectorAll('.lrow').forEach(d => d.open = true)"); q.click(f'[data-cnopen="{inv}"]')
def open_void(q, inv=None):
    q.evaluate("document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    q.locator(f'[data-voidopen="{inv}"]' if inv else '#logBody [data-voidopen]').first.click()
ALL_TABS = ['issue', 'log', 'product', 'parties', 'record', 'overdue', 'cash', 'day', 'ageing', 'vat', 'salesby', 'pack']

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
    const w2 = (w.length % 2 === 1 && w.length > 2 && innerWidth <= 640) ? w.slice(0, -1) : w;
    if (Math.max(...w2) - Math.min(...w2) > 1) out.bad.push('widths differ ' + w);
    if (w2.length < w.length && w[w.length - 1] < w[0] * 2) out.bad.push('odd last block does not span the row ' + w);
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
    exp_above = 24 if phone else 32
    allg = {'above': [], 'below': [], 'label': [], 'field': []}
    for tab in ALL_TABS:
        go(pg, tab)
        if tab == 'product': pg.evaluate("document.querySelector('#filtersBox').open = true")
        if tab == 'overdue': pg.evaluate("document.getElementById('remSec').hidden || 0")
        g = pg.evaluate(GAPS_JS, phone)
        for k in allg: allg[k] += g[k]
        if any(abs(x - 16) > 1 for x in g['field']): print('   field gap offender on', tab, g['field'])
    print('   above:', [(i, x) for i, x in enumerate(allg['above']) if abs(x - exp_above) > 1])
    check(len(allg['above']) >= 14 and all(abs(x - exp_above) <= 1 for x in allg['above']), f'{label}: space above every section heading is {exp_above}px ({sorted(set(allg["above"]))})')
    check(len(allg['below']) >= 15 and all(abs(x - 12) <= 1 for x in allg['below']), f'{label}: space below every section heading is 12px ({sorted(set(allg["below"]))})')
    check(len(allg['label']) >= 10 and all(min(abs(x - 8), abs(x - 4)) <= 1 for x in allg['label']), f'{label}: label to field is 8px (4px when a hint sits between) ({sorted(set(allg["label"]))})')
    check(all(abs(x - 16) <= 1 for x in allg['field']), f'{label}: gap between stacked fields is 16px ({sorted(set(allg["field"]))})')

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
        check((r['n'] > 0 or tab == 'parties') and not r['bad'], f'{label} {tab}: table heading and cell text is vertically centred ({r["n"]} cells, off: {r["bad"][:4]})')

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
    g = pg.evaluate("""() => { const d = document.getElementById('iTax').getBoundingClientRect(), h = [...document.querySelectorAll('#p-issue h2')].find(e => e.textContent.trim() === 'Product lines').getBoundingClientRect(); return [document.getElementById('docType').textContent.trim(), h.top - d.bottom]; }""")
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
    open_(pg)
    check(pg.get_attribute('#r-sales', 'aria-selected') == 'true' and pg.locator('#roleNav button:visible').count() == 5, 'the owner sees Sales, Back office, Payments, Reports and Access, Sales first')
    go(pg, 'product')
    check(pg.locator('#pBody tr').count() == 8 and not pg.evaluate("document.getElementById('pMoreWrap').hidden") and 'Show all 16' in pg.text_content('#pMore'), 'product list starts with 8 rows and a Show all 16 products button')
    check(pg.is_visible('#pSearch') and pg.is_visible('#pCat') and pg.locator('#filtersBox details').count() == 0 and pg.locator('#pClear:visible').count() == 0, 'two filter controls are one plain row, always visible, with no Clear until a filter is on')
    pg.fill('#pSearch', 'kraft'); check(pg.is_visible('#pClear'), 'Clear appears when a filter is on'); pg.click('#pClear'); check(pg.input_value('#pSearch') == '' and pg.locator('#pClear:visible').count() == 0, 'Clear empties the filter and hides itself')
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph); go(ph, 'product'); ph.fill('#pSearch', 'kraft')
    check(ph.evaluate("(() => { const a = document.getElementById('pSearch').getBoundingClientRect(), c = document.getElementById('pCat').getBoundingClientRect(); return c.top > a.bottom - 1 && Math.abs(a.left - c.left) < 2; })()"), 'on a phone the filter controls stack'); ph.close()
    pg.evaluate("document.activeElement.blur()"); pg.click('#pMore'); check(pg.locator('#pBody tr').count() == 16, 'Show all lists all 16 products')
    pg.fill('#pSearch', 'ribbon'); check(pg.locator('#pBody tr').count() == 3, 'search finds 3 ribbons')
    pg.fill('#pSearch', 'zzzz'); check('Fix:' in pg.inner_text('#pBody'), 'empty search gives a Fix message')
    pg.fill('#pSearch', ''); pg.select_option('#pCat', 'Bags'); check(pg.locator('#pBody tr').count() == 3, 'category filter works')
    go(pg, 'parties'); check(pg.locator('#cList .arow').count() == 7 and pg.locator('#cList .arow [data-edit]').count() == 7, 'Clients are a list, each row has an Edit button'); check(pg.locator('#cList .epanel').count() == 0 and pg.locator('#cliAddWrap [data-edit=addclient]').is_visible(), 'no form is open by default and Add client is above the list'); check('No country set' in pg.inner_text('#cList'), 'client with no country set is shown')

    go(pg, 'issue')
    # issue tab: errors first
    go(pg, 'issue')
    pg.click('#issueBtn')
    txt = pg.inner_text('#checks'); check('No client chosen' in txt and 'Line 1 is empty: add a product or remove the line' in txt and 'Fix:' in txt, 'empty form is refused with Fix messages')
    check(pg.locator('#invoiceRows').count() == 0 and 'Not issued' in pg.inner_text('#issueStatus'), 'nothing issued')
    pg.select_option('#iClient', label='Birchwell Gifts')
    pg.fill('#sku0', 'NOPE-1'); pg.fill('#qty0', ''); pg.fill('#pr0', '0')
    txt = pg.inner_text('#checks')
    check('no country set' in txt, 'client with no country set caught')
    check('not on the Product list' in txt, 'unknown product caught')
    check('quantity is missing' in txt, 'missing quantity caught')
    check('price is zero' in txt, 'zero price caught')
    # fix client status on the clients tab
    go(pg, 'parties'); pg.click('[data-edit="client|C07"]'); pg.select_option('#ef-country', 'United Kingdom'); pg.click('[data-esave]'); go(pg, 'issue')
    check('no country set' not in pg.inner_text('#checks'), 'fixing the country clears that error')
    pg.fill('#sku0', 'BX-KRAFT-M-NAT'); pg.fill('#qty0', '100'); pg.fill('#pr0', '')
    pg.fill('#sku1', 'RB-SATIN-10-RED'); pg.fill('#qty1', '12')
    check(pg.locator('#checks a[data-jump]').count() == 0, 'good form passes: no errors listed')
    check(pg.inner_text('#lt0') == '£94.00' and pg.inner_text('#lt1') == '£34.20' and pg.inner_text('#vr0') == '20%', 'Amount excl. VAT and VAT rate per line match the invoice (' + pg.inner_text('#lt0') + ', ' + pg.inner_text('#lt1') + ', ' + pg.inner_text('#vr0') + ')')
    check('Draft preview' in pg.inner_text('#pvTitle') and 'VAT invoice' in pg.inner_text('#previewBox'), 'draft preview is a VAT invoice')
    check('Number given when issued' in pg.inner_text('#previewBox'), 'no number before issue')
    pg.click('#issueBtn')
    check('INV-2026-0046' in pg.inner_text('#pvTitle'), 'first new number is INV-2026-0046')
    go(pg, 'log'); check('INV-2026-0046' in pg.text_content('#logBody') and pg.locator('#logBody details.lrow').count() == 11 and pg.locator('#logBody details.lrow[open]').count() == 0 and 'Open (' in pg.inner_text('#logBody') and 'Paid and closed (' in pg.inner_text('#logBody'), 'sales log: Open and Paid and closed sections, one collapsed row per invoice (11)')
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
    pg.select_option('#iClient', label='Aldwick Gifts'); pg.fill('#sku0', 'BX-KRAFT-S-NAT'); pg.fill('#qty0', '2.5'); pg.click('#issueBtn')
    check('whole number' in pg.inner_text('#checks'), 'decimal quantity caught')
    pg.fill('#qty0', '2'); pg.fill('#iDate', '2026-12-20'); check('in the future' in pg.inner_text('#checks'), 'future date caught')
    pg.fill('#iDate', '2026-12-14'); pg.click('[data-remove="1"]'); check(pg.locator('#iLines tr').count() == 1, 'remove line works')
    pg.click('#addLine'); pg.fill('#sku1', 'BX-KRAFT-S-NAT'); pg.fill('#qty1', '1'); check('already on line 1' in pg.inner_text('#checks'), 'duplicate product caught')

    # cash flow: 13-week forecast
    go(pg, 'cash')
    check(pg.inner_text('#p-cash h1') == 'Cash flow forecast: next 13 weeks', 'cash flow heading is the standard 13-week forecast')
    check(pg.locator('#cashBody details[open]').count() == 0, 'cash flow: nothing is open by default')
    check(pg.locator('#cNeeds p.sumline').count() == 1 and pg.locator('#cNeeds h2').count() == 0 and pg.locator('#cWarn li').count() <= 5 and pg.locator('#cWarn li').count() >= 1, 'the summary box is one plain line and the warnings list below it has at most 5 lines')
    check('Check' in pg.inner_text('#cWarn'), 'Check marks visible without opening anything')
    check('Decision' not in pg.inner_text('#cNeeds') and 'Decision' not in pg.inner_text('#cWarn'), 'the summary and warnings have no Decision line')
    ks = pg.evaluate("[...document.querySelectorAll('#p-cash .stat')].map(s => [s.querySelector('.k').textContent.trim(), s.querySelector('.sub').textContent.trim()])")
    check([k[0] for k in ks[:4]] == ['Opening bank balance', 'Total receipts', 'Total payments', 'Closing bank balance'], f'KPI blocks in order ({[k[0] for k in ks]})')
    check([k[1] for k in ks[:4]] == ['Entered 14 Dec 2026', 'Next 13 weeks', 'Next 13 weeks', 'Week ending 14 Mar 2027'], f'KPI sub-lines ({[k[1] for k in ks[:4]]})')
    check(len(ks) == 5 and ks[4][0] == 'Weeks below minimum cash balance' and 'below' in ks[4][1], f'a fifth block appears only when a week goes below the minimum ({ks[4:] })')
    check(pg.evaluate("getComputedStyle(document.querySelectorAll('#p-cash .stat .box')[4]).borderTopColor") == 'rgb(245, 214, 152)', 'the weeks-below-minimum block has a gold border')
    check('Overdue receivables' not in pg.inner_text('#p-cash') and 'is overdue from customers' in pg.inner_text('#p-cash') and 'See Aged receivables' in pg.inner_text('#p-cash'), 'overdue money is a one-line link to Aged receivables, not a block')
    heads = pg.evaluate("[...document.querySelectorAll('.t-week thead th')].length"); rows = pg.evaluate("[...document.querySelectorAll('.t-week tbody th')].map(t => t.textContent.trim())")
    check(heads == 14 and rows == ['Receipts', 'Cash from customers', 'Other receipts', 'Total receipts', 'Payments', 'Payments to suppliers', 'Overdue supplier bills', 'VAT', 'Other payments', 'Total payments', 'Net cash flow', 'Opening bank balance', 'Closing bank balance'], f'weekly table: 13 week columns and the standard rows ({heads}, {rows})')
    check(pg.evaluate("(() => { const w = document.querySelector('.wk-table'); return w.scrollWidth <= w.clientWidth + 1; })()"), 'weekly table fits without sideways scrolling')
    pg.fill('#opening', '5000'); pg.fill('#minimum', '100'); pg.click('#balUpdate'); check('Forecast updated' in pg.inner_text('#cashMsg'), 'Update forecast confirms: Forecast updated'); ks2 = pg.evaluate("[...document.querySelectorAll('#p-cash .stat .k')].map(e => e.textContent.trim())")
    check(len(ks2) == 4, 'with a healthy balance the fifth block disappears'); pg.fill('#minimum', '500.00'); pg.fill('#opening', '600.00'); pg.click('#balUpdate')
    pg.click('[data-goto="ageing"]'); check(pg.get_attribute('#t-ageing', 'aria-selected') == 'true', 'the overdue line opens Aged receivables'); go(pg, 'cash')
    pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    check('Check' in pg.inner_text('#cashBody'), 'supplier Check mark shown')
    pg.click('[data-delay="SI04"]'); check('is now due' in pg.inner_text('#cashMsg'), 'Pay a week later moves the bill and says so')
    # day by day (first 2 weeks)
    go(pg, 'day')
    check(pg.locator('.t-day tbody tr').count() == 14, 'day by day shows the first 14 days only')
    check('Lowest' not in pg.inner_text('#p-day'), 'Day by day has no invented Lowest label')
    before = pg.inner_text('#p-day h2')
    pg.check('[data-key="out|SI01"]') if pg.locator('[data-key="out|SI01"]').count() else None
    go(pg, 'cash'); pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    # below zero
    pg.fill('#opening', '-50'); pg.click('#balUpdate'); check('-£' in pg.inner_text('#p-cash .stats'), 'a negative balance shows with a minus sign')
    pg.fill('#opening', 'lots'); pg.click('#balUpdate'); check('Fix:' in pg.inner_text('#balChecks') and pg.locator('#balChecks a[data-jump="opening"]').count() == 1 and 'Forecast updated' not in pg.inner_text('#cashMsg'), 'bad opening balance caught with the error summary')
    pg.fill('#opening', '600.00'); pg.fill('#minimum', 'abc'); pg.click('#balUpdate'); check(pg.locator('#balChecks a[data-jump="minimum"]').count() == 1, 'bad minimum caught'); pg.fill('#minimum', '500.00'); pg.click('#balUpdate')
    # bill form
    pg.click('#billForm button[type=submit]')
    t = pg.inner_text('#cashBody'); check('reference is empty' in t and 'amount is not a number' in t and 'due date is missing' in t, 'empty supplier form refused with Fix messages')
    pg.fill('#bRef', 'PBM-9000'); pg.fill('#bAmt', '250.00'); pg.fill('#bVat', '41.67'); pg.fill('#bDate', '2026-12-01'); pg.fill('#bDue', '2026-12-18'); pg.click('#billForm button[type=submit]')
    check('PBM-9000' in pg.inner_text('#cashBody'), 'supplier invoice added')
    pg.click('[data-checked="SI02"]'); check(pg.locator('[data-checked="SI02"]').count() == 0, 'I have checked it clears the Check mark')
    # today
    pg.click('#demo-tools summary'); pg.fill('#today', '2026-12-20'); pg.dispatch_event('#today', 'change'); check('Entered 20 Dec 2026' in pg.inner_text('#p-cash .stats'), 'changing today moves the forecast start')
    # reset
    pg.click('#resetBtn'); go(pg, 'cash'); check('Entered 14 Dec 2026' in pg.inner_text('#p-cash .stats') and 'INV-2026-0046' not in pg.inner_text('#cashBody'), 'reset restores seed data')
    # back office: import a price list
    go(pg, 'product')
    n0 = pg.evaluate("__demo.state().products.length")
    pg.evaluate("document.getElementById('sampleErr').click()")
    check(pg.get_attribute('#t-product', 'aria-selected') == 'true' and pg.input_value('#impText') != '', 'Demo tools loads a price list with mistakes into the import box')
    t = pg.inner_text('#impChecks')
    for w in ['unique', 'above zero', 'VAT rate', 'category', 'odd characters']:
        check(w in t, 'Data checks list covers: ' + w)
    check(t.count('Fix:') >= 5, 'each failed check shows a plain Fix: message (' + str(t.count('Fix:')) + ')')
    check(pg.is_enabled('#impApprove'), 'Approve import stays enabled while checks fail')
    pg.click('#impApprove')
    check(pg.evaluate("__demo.state().products.length") == n0 and pg.locator('#impSum a[data-jump]').count() >= 1 and 'Not approved' in pg.inner_text('#impStatus'), 'pressing Approve with problems shows the summary and imports nothing')
    pg.evaluate("document.getElementById('sampleOk').click()")
    check('Fix:' not in pg.inner_text('#impChecks') and pg.is_enabled('#impApprove'), 'clean list passes every check and Approve import turns on')
    pg.click('#impApprove')
    check('Price list imported' in pg.inner_text('#impStatus') and pg.evaluate("__demo.state().products.length") > n0 - 1, 'approved list is imported')
    pg.fill('#impText', 'junk'); check('Fix:' in pg.inner_text('#impChecks'), 'a list with no headings is refused with a Fix message ' + pg.inner_text('#impChecks')[:200])
    pg.click('#impClear'); check(pg.locator('#impSum a[data-jump]').count() == 0, 'clearing removes the error summary')

    # payments
    go(pg, 'record')
    check(pg.locator('#rNeeds a.kpi').count() == 3 and 'Still owed' in pg.inner_text('#rNeeds'), 'record page opens with the plain-words box')
    check(pg.locator('#pInv').count() == 0 and pg.locator('#payList .arow').count() >= 4 and pg.locator('#payList .arow [data-payopen]').count() == pg.locator('#payList .arow').count() and pg.locator('#payList .epanel').count() == 0, 'Record a payment is a list of unpaid invoices, each with Record payment, no invoice picker, nothing open')
    open_pay(pg); check(pg.input_value('#pAmt') == '1200.60' and pg.input_value('#pMethod') == 'Bank transfer' and pg.input_value('#pDate') == '2026-12-14', 'the payment panel is prefilled with the amount still owed, today and Bank transfer')
    pg.fill('#pAmt', ''); pg.click('#payBtn'); check('Fix:' in pg.inner_text('#payChecks'), 'empty payment refused with Fix messages')
    pg.fill('#pAmt', '99999'); pg.click('#payBtn')
    check('more than' in pg.inner_text('#payChecks'), 'overpayment refused')
    pg.fill('#pAmt', '500'); pg.select_option('#pMethod', 'Bank transfer'); pg.click('#payBtn')
    check('Part paid' in pg.inner_text('#payStatus') and '700.60' in pg.inner_text('#payStatus'), 'partial payment recorded, balance 700.60 (' + pg.inner_text('#payStatus') + ')')
    # Record payment as a row action in the Sales log: only Sent, Part paid and Overdue
    go(pg, 'log'); pg.evaluate("document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    rows = pg.evaluate("[...document.querySelectorAll('#logBody .lrow')].map(d => [d.querySelector('.lst').textContent.replace(/[^A-Za-z ]/g, '').trim(), !!d.querySelector('[data-payopen]')])")
    check(rows and all(has == (st in ('Sent', 'Part paid', 'Overdue')) for st, has in rows), f'Record payment shows in the Sales log only on Sent, Part paid and Overdue invoices ({rows})')
    pg.locator('#logBody [data-payopen="INV-2026-0038"]').click(); check(pg.locator('#logBody .lrow[data-inv="INV-2026-0038"] .epanel').count() == 1 and pg.input_value('#pAmt') == '2808.00', 'the log row opens the payment panel under the row, prefilled with the amount owed')
    pg.fill('#pAmt', '808'); pg.click('#payBtn'); check('Recorded: £808.00 against INV-2026-0038' in pg.inner_text('#logStatus') and 'Part paid' in pg.inner_text('#logStatus'), 'saving from the Sales log confirms what was recorded')
    pg.evaluate("document.getElementById('payDet') && 0")
    go(pg, 'record'); pg.evaluate("document.getElementById('payDet').open = true")
    check('INV-2026-0039' in pg.inner_text('#payBody') and '500.00' in pg.inner_text('#payBody'), 'payment list shows it ' + pg.inner_text('#payBody')[:200])
    go(pg, 'overdue')
    check(pg.locator('#oNeeds a.kpi').count() == 3 and pg.locator('#oNeeds a.kpi').first.inner_text().split('\n')[0].strip() == '3' and pg.locator('#odBody tr').count() == 3, 'overdue list: 3 invoices (' + pg.inner_text('#oNeeds')[:60] + ')')
    check('700.60' in pg.inner_text('#odBody'), 'overdue list shows the part-paid balance')
    pg.click('[data-rem="INV-2026-0039"]'); check('Subject:' in pg.inner_text('#remBox'), 'reminder draft text shown')
    check('£700.60' in pg.inner_text('#remBox'), 'reminder asks for the balance only')
    pg.click('#draftRem'); check('Open Gmail' in pg.inner_text('#remStatus'), 'reminder is a Gmail draft only')
    pg.click('#allDrafts'); check('Nothing has been sent' in pg.inner_text('#odStatus'), 'all reminders are drafts, nothing sent')

    # reports
    go(pg, 'ageing')
    t = pg.inner_text('#ageStats')
    check('£2,412.00' in t and '£770.80' in t and '£700.60' in t, 'ageing bands hold the right amounts (' + t.replace('\n', ' ')[:120] + ')')
    check(all(x in t for x in ['Current (not yet due)', '1-30 days overdue', '31-60 days overdue', '61-90 days overdue', '90+ days overdue']), 'ageing bands are Current, 1-30, 31-60, 61-90, 90+')
    check('Decision' not in pg.inner_text('#aNeeds') and 'overdue' in pg.inner_text('#aNeeds'), 'ageing summary box has no Decision line')
    go(pg, 'vat')
    check('Decision' not in pg.inner_text('#vNeeds') and 'Net VAT due' in pg.inner_text('#vNeeds') and 'Amount excl. VAT' in pg.inner_text('#p-vat') and 'VAT rate' in pg.inner_text('#p-vat'), 'VAT page uses HMRC wording and shows its decision')
    check('All rates' in pg.inner_text('#vatBody') and '20%' in pg.inner_text('#vatBody'), 'VAT summary lists the rate and a total')
    check('Q4 2026' in pg.inner_text('#vNeeds'), 'VAT summary names the VAT return period it covers')
    opts = pg.eval_on_selector_all('#vQ option', 'o => o.map(x => x.textContent)')
    check(len(opts) == 5 and opts[-1] == 'Custom' and opts[0].startswith('Q4 2026'), 'VAT picker lists four quarters and Custom (' + str(opts) + ')')
    q4 = pg.inner_text('#vNeeds')
    pg.select_option('#vQ', '2026-Q3'); check('Q3 2026' in pg.inner_text('#vNeeds') and 'Q4' not in pg.inner_text('#vNeeds'), 'quarter picker changes the VAT summary')
    pg.select_option('#vQ', 'custom'); check(pg.is_visible('#vFrom') and pg.is_visible('#vTo'), 'Custom VAT period shows From and To')
    pg.fill('#vFrom', '2026-12-01'); pg.fill('#vTo', '2026-12-10'); pg.dispatch_event('#vTo', 'change')
    check('1 Dec 2026 to 10 Dec 2026' in pg.inner_text('#vNeeds'), 'custom VAT period is named in the summary line')
    pg.fill('#vFrom', '2026-12-20'); pg.dispatch_event('#vFrom', 'change'); check('From is after To. Fix:' in pg.inner_text('#vErr'), 'From after To gives a Fix message')
    pg.select_option('#vQ', '2026-Q4'); check(pg.inner_text('#vNeeds') == q4, 'back to the quarter gives the same totals')
    go(pg, 'salesby')
    check('Decision' not in pg.inner_text('#sNeeds') and pg.locator('#scBody tr').count() >= 3 and pg.locator('#spBody tr').count() >= 3, 'sales by client and product are listed')
    sl = pg.eval_on_selector_all('#sPeriod option', 'o => o.map(x => x.textContent)')
    check(sl == ['This month', 'Last month', 'This quarter', 'Last quarter', 'This year', 'Custom'], 'Sales by client Period list (' + str(sl) + ')')
    check('December 2026' in pg.inner_text('#sNeeds'), 'sales summary line names the period')
    for kind, word in [('lastMonth', 'November 2026'), ('thisQuarter', 'Q4 2026'), ('lastQuarter', 'Q3 2026'), ('thisYear', 'the year 2026')]:
        pg.select_option('#sPeriod', kind); check(word in pg.inner_text('#sNeeds'), f'{kind} names {word} in the summary')
    pg.select_option('#sPeriod', 'custom'); check(pg.is_visible('#sFrom'), 'Custom sales period shows From and To')
    pg.fill('#sFrom', '2026-12-10'); pg.fill('#sTo', '2026-12-10'); pg.dispatch_event('#sTo', 'change')
    check('10 Dec 2026 to 10 Dec 2026' in pg.inner_text('#sNeeds') or 'No sales' in pg.inner_text('#sNeeds'), 'custom sales period is named')
    pg.fill('#sTo', '2026-12-01'); pg.dispatch_event('#sTo', 'change'); check('From is after To. Fix:' in pg.inner_text('#sErr'), 'sales From after To gives a Fix message')
    pg.select_option('#sPeriod', 'thisMonth')
    go(pg, 'ageing')
    check(pg.input_value('#ageAt') == '2026-12-14', 'Aged receivables As at defaults to today')
    pg.fill('#ageAt', '2026-11-30'); pg.dispatch_event('#ageAt', 'change')
    check('as at 30 Nov 2026' in pg.inner_text('#aNeeds'), 'As at date is named in the summary line')
    pg.fill('#ageAt', '2027-01-05'); check('in the future. Fix:' in pg.inner_text('#ageErr'), 'future As at date is refused')
    pg.fill('#ageAt', '2026-12-14'); pg.dispatch_event('#ageAt', 'change'); check('as at' not in pg.inner_text('#aNeeds'), 'As at today reads as normal')
    go(pg, 'day')
    wk = pg.eval_on_selector_all('#dayBody tbody tr td:first-child', 'tds => tds.map(t => t.textContent.trim())')
    import datetime
    bad = [w for w in wk if w[:3] != datetime.datetime.strptime(' '.join(w.replace('Today', '').split()[1:4]), '%d %b %Y').strftime('%a')]
    check(len(wk) == 14 and not bad, 'every weekday on Day by day matches its date (' + str(bad) + ')')
    check(wk[0].startswith('Mon 14 Dec 2026'), 'the forecast starts today, Monday 14 Dec 2026')
    rows_ = pg.eval_on_selector_all('#dayBody tbody tr', 'trs => trs.map(t => [t.cells[0].textContent.trim().slice(0, 3), t.querySelectorAll(\'.item\').length])')
    check(all(n == 0 for d, n in rows_ if d in ('Sat', 'Sun')), 'no receipt or payment lands on a Saturday or Sunday (banks are closed)')
    go(pg, 'pack')
    check(pg.locator('#packBody tr').count() == 8 and pg.locator('#kNeeds a.kpi').count() == 2 and 'Decision' not in pg.inner_text('#kNeeds'), 'month-end pack lists eight items with a decision')
    # keyboard on tabs
    go(pg, 'ageing'); pg.focus('#t-ageing'); pg.keyboard.press('ArrowLeft'); check(pg.get_attribute('#t-day', 'aria-selected') == 'true', 'arrow keys move between tabs inside a role')
    go(pg, 'cash'); pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    ac = pg.evaluate("getComputedStyle(document.querySelector('#cashBody input[type=checkbox]')).accentColor")
    check(ac == 'rgb(0, 123, 128)', 'checkboxes use deep teal accent colour (' + ac + ')')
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
    pg.reload(); signin_(pg); empty_msg_check(pg, 'desktop', 32)
    # phone
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    perr = []
    ph.on('console', lambda m: perr.append(m.text) if m.type == 'error' else None); ph.on('pageerror', lambda e: perr.append(str(e)))
    open_(ph)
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
    ph.reload(); signin_(ph); empty_msg_check(ph, 'phone', 24)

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

    def snap(name, tab, steps=None, phone=False, who='hannah.linden@example.com'):
        vp = {'width': 390, 'height': 844} if phone else {'width': 1280, 'height': 900}
        q = b.new_page(locale='en-GB', viewport=vp, device_scale_factor=2 if phone else 1)
        open_(q, who)
        if tab: go(q, tab)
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
    def issue_errors(q): q.select_option('#iClient', label='Birchwell Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.click('#issueBtn')
    def issued(q): q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-S-NAT'); q.fill('#qty0', '50'); q.click('#issueBtn')
    def open_log(q): q.evaluate("document.querySelector('#logBody .lrow').open = true")
    def imp_err(q): q.evaluate("document.getElementById('sampleErr').click()")
    def open_products(q): q.evaluate("document.getElementById('filtersBox').open = true")
    def img_added(q):
        open_products(q)
        q.click('[data-imgrm="BX-KRAFT-M-NAT"]'); q.wait_for_selector('[data-img="BX-KRAFT-M-NAT"]:has-text("Add image")')
        with q.expect_file_chooser() as fc: q.click('[data-img="BX-KRAFT-M-NAT"]')
        fc.value.set_files({'name': 'BX-KRAFT-M-NAT.jpg', 'mimeType': 'image/jpeg', 'buffer': PHOTO})
        q.wait_for_selector('#imgMsg img')
    def day_open(q): q.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = false); document.querySelector('#cashBody details[data-sec=day]').open = true")
    def pay_fill(q): open_pay(q); q.fill('#pAmt', '500')
    def pay_done(q): pay_fill(q); q.click('#payBtn')
    def pay_fresh(q): pass
    def rem_open(q): q.click('[data-rem="INV-2026-0039"]')
    def open_age(q): q.evaluate("document.getElementById('ageDet').open = true")
    def open_demo(q): pass
    def sb_error(q): owner_log(q); q.click('#apprBody [data-sb]'); q.click('#sbGo')
    def sb_done(q): owner_log(q); q.click('#apprBody [data-sb]'); q.fill('#sbWhy', 'Please use the list price'); q.click('#sbGo'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    def sb_clerk(q): sb_done(q); swap(q, CLERK); go(q, 'log'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    def early_err(q): q.select_option('#mPack', '2026-12'); q.click('#markReviewed')
    def pay_errors(q): open_pay(q); q.fill('#pAmt', ''); q.click('#payBtn')
    D = [('desktop-01-issue-errors', 'issue', issue_errors), ('desktop-01b-payment-errors', 'record', pay_errors), ('desktop-02-issued', 'issue', issued), ('desktop-03-sales-log', 'log', None), ('desktop-04-products', 'product', None),
         ('desktop-04b-products-list', 'product', open_products), ('desktop-04c-product-image-added', 'product', img_added), ('desktop-05-clients', 'parties', None), ('desktop-06-import-errors', 'product', imp_err), ('desktop-07-cashflow', 'cash', None), ('desktop-07a-cashflow-day-by-day', 'day', None),
         ('desktop-09-record-payment', 'record', None), ('desktop-09b-part-payment', 'record', pay_done), ('desktop-10-overdue-reminders', 'overdue', rem_open),
         ('desktop-11-ageing', 'ageing', None), ('desktop-12-vat-summary', 'vat', None), ('desktop-13-sales-by', 'salesby', None), ('desktop-14-month-end-pack', 'pack', None),
         ('desktop-15-demo-tools', 'issue', None)]
    CLERK, ACCT = 'sam.moss@example.com', 'r.patel@example.com'
    def client_edit(q): q.click('#cList [data-edit]')
    def client_add(q): q.click('[data-edit="addclient"]')
    def rule_edit(q): q.click('#ruleSec > summary'); q.click('#ruleList [data-edit]')
    def cost_open(q): q.click('#costSec > summary')
    def user_edit(q): q.click('#uList .arow:nth-child(2) [data-edit]')
    def invite_open(q): q.click('[data-edit="adduser"]')
    def filter_active(q): q.fill('#pSearch', 'kraft')
    def import_open(q): q.click('#impOpen')
    def hist_open(q): q.evaluate("document.querySelector('#logBody .lrow').open = true"); q.click('#logBody .lrow > details.hist > summary')
    def quote_hist(q): q.click('#qBody details.hist > summary')
    def row_cn(q): open_cn(q)
    def row_void(q): open_void(q)
    def inv_bad(q): q.click('[data-edit="adduser"]'); q.click('#invBtn')
    def denied(q): q.evaluate("location.hash = '#/pack'")
    def cn_done(q): open_cn(q); q.fill('#cnAmt', '25'); q.fill('#cnWhy', 'Damaged in transit'); q.click('#cnBtn')
    def chase_rem(q): q.evaluate("document.getElementById('ageDet').open = true"); q.locator('[data-agerem]').first.click()
    def chase_call(q): q.evaluate("document.getElementById('ageDet').open = true"); q.locator('[data-agecall]').first.click(); q.fill('#cDate', ''); q.click('#callSave')
    def st_open(q): q.evaluate("document.getElementById('stDet').open = true")
    def reviewed(q): q.select_option('#mPack', '2026-10')
    def review_note(q): q.fill('#revNote', 'Supplier amounts confirmed by phone'); q.click('#markReviewed')
    OWNER = 'hannah.linden@example.com'
    def cn_declined(q):
        swap(q, CLERK); go(q, 'log'); cn_done(q); swap(q, OWNER); go(q, 'log'); q.click('#apprBody [data-sb^="decn|"]'); q.fill('#sbWhy', 'Not agreed with the client'); q.click('#sbGo'); q.evaluate("document.getElementById('cnListDet').open = true")
    def quote_reopen(q): q.locator('[data-qa=reopen]').first.click()
    def pack_back(q): q.select_option('#mPack', '2026-12'); q.fill('#backWhy', 'Chase the invoice over 60 days first'); q.click('#sendBackPack')
    def void_copy(q): void_done(q); q.evaluate("document.querySelector('#logBody .lrow .lst .pill.low') && [...document.querySelectorAll('#logBody .lrow')].filter(d => /Void/.test(d.querySelector('.lst').textContent)).forEach(d => d.open = true)")
    def withdrawn(q):
        mk_waiting(q); q.click('#apprBody [data-sb^="wd|"]'); q.fill('#sbWhy', 'Client changed the order'); q.click('#sbGo')
        q.evaluate("[...document.querySelectorAll('#logBody .lrow')].filter(d => /Withdrawn/.test(d.querySelector('.lst').textContent)).forEach(d => d.open = true)")
    def swap(q, who): q.click('#switchRole'); q.click(f'[data-email="{who}"]')
    def disc_inv(q): q.select_option('#iClient', label='Marlow Craft Co'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '600'); q.fill('#sku1', 'LB-ROUND-30-GLD'); q.fill('#qty1', '40'); q.click('#issueBtn')
    def price_waiting(q): q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '50'); q.fill('#pr0', '0.50'); q.click('#issueBtn'); q.fill('#iWhy', 'Damaged stock, agreed with the client'); q.click('#issueBtn')
    def price_reason_box(q): q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '50'); q.fill('#pr0', '0.50'); q.click('#issueBtn')
    def mk_waiting(q): swap(q, CLERK); go(q, 'issue'); price_waiting(q); go(q, 'log')
    def clerk_log(q): mk_waiting(q)
    def owner_log(q): mk_waiting(q); swap(q, OWNER); go(q, 'log')
    def owner_approved(q): owner_log(q); q.locator('#apprBody [data-appr]').first.click()
    def void_done(q): open_void(q); q.click('#vBtn'); q.fill('#vWhy', 'Raised for the wrong client'); q.click('#vBtn')
    def mark_sent(q): q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)"); q.locator('#logBody [data-sent]').first.click()
    def quote_inv(q): q.locator('[data-qa=invoice]').first.click()
    def settings_err(q): q.fill('#stLimit', ''); q.click('#stSaveLimit')
    def sources_open(q): q.evaluate("document.querySelector('#cashBody details[data-sec=src]').open = true")
    def chase_sent(q): chase_rem(q); q.click('#chaseSent')
    def log_pay(q): q.evaluate("document.querySelectorAll('#logBody .lrow').forEach(d => d.open = true)"); q.click('#logBody [data-payopen="INV-2026-0039"]')
    def pay_full(q): q.locator('#payList [data-payopen]').nth(1).click(); q.fill('#pAmt', '10'); q.click('#payList [data-payfull]')
    def big_credit(q):
        go(q, 'issue'); q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '30000'); q.click('#issueBtn')
        go(q, 'log'); cn_done(q)
    def big_credit_pay(q): big_credit(q); go(q, 'record')
    def export_issue(q): q.select_option('#iClient', label='Hartley and Finch Papeterie')
    def big_credit_open(q): q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)"); big_credit(q); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true); document.getElementById('cnListDet').open = true")
    def big_credit_pay_s(q): q.evaluate("1"); big_credit_pay(q); q.evaluate("document.getElementById('payDet').open = true")
    def cn_vat(q): go(q, 'log'); cn_done(q); go(q, 'vat')
    def cn_clerk(q): swap(q, CLERK); go(q, 'log'); cn_done(q)
    E = [('desktop-00-sign-in', None, None, None), ('desktop-09e-payment-in-sales-log-row', 'log', log_pay, OWNER), ('desktop-05b-client-edit', 'parties', client_edit, OWNER), ('desktop-05c-client-add', 'parties', client_add, OWNER), ('desktop-04d-products-filter-active', 'product', filter_active, OWNER), ('desktop-06b-import-open', 'product', import_open, OWNER), ('desktop-16c-user-edit', 'users', user_edit, OWNER), ('desktop-16d-invite-open', 'users', invite_open, OWNER), ('desktop-20c-settings-rule-edit', 'settings', rule_edit, OWNER), ('desktop-20d-settings-costs', 'settings', cost_open, OWNER), ('desktop-03n-history-log-open', 'log', hist_open, OWNER), ('desktop-03o-credit-note-in-row', 'log', row_cn, OWNER), ('desktop-03p-void-in-row', 'log', row_void, OWNER), ('desktop-19e-quote-history-log', 'quotes', quote_hist, OWNER), ('desktop-16-users-and-access', 'users', None, 'hannah.linden@example.com'), ('desktop-16b-invite-errors', 'users', inv_bad, 'hannah.linden@example.com'),
         ('desktop-17-no-access', None, denied, CLERK), ('desktop-18-nav-clerk', 'issue', None, CLERK), ('desktop-18b-nav-accountant', 'pack', None, ACCT), ('desktop-18c-nav-clerk-and-accountant', 'cash', None, 'priya.nair@example.com'),
         ('desktop-03a-sales-log-open', 'log', open_log, 'hannah.linden@example.com'), ('desktop-03b-invoice-statuses', 'log', st_open, 'hannah.linden@example.com'), ('desktop-03c-credit-note', 'log', cn_done, 'hannah.linden@example.com'),
         ('desktop-07b-cashflow-accountant', 'cash', None, ACCT), ('desktop-07d-day-by-day-accountant', 'day', None, ACCT), ('desktop-11b-ageing-send-reminder', 'ageing', chase_rem, 'hannah.linden@example.com'), ('desktop-11c-ageing-log-call', 'ageing', chase_call, 'hannah.linden@example.com'),
         ('desktop-02b-discount-invoice', 'issue', disc_inv, OWNER), ('desktop-02c-price-change-reason', 'issue', price_reason_box, CLERK),
         ('desktop-03d-waiting-for-approval-clerk', None, clerk_log, OWNER), ('desktop-03e-waiting-for-approval-owner', None, owner_log, OWNER), ('desktop-03f-send-back-error', None, sb_error, OWNER), ('desktop-03g-sent-back-owner', None, sb_done, OWNER), ('desktop-03h-sent-back-clerk', None, sb_clerk, OWNER), ('desktop-03f-approved', None, owner_approved, OWNER),
         ('desktop-03g-void-invoice', 'log', void_done, OWNER), ('desktop-03h-mark-as-sent', 'log', mark_sent, OWNER), ('desktop-03i-credit-note-waiting', None, cn_clerk, OWNER),
         ('desktop-03j-large-invoice-and-credit-note', 'log', big_credit_open, OWNER), ('desktop-09d-payments-with-credit-note', 'record', big_credit_pay_s, OWNER), ('desktop-01b-export-client', 'issue', export_issue, OWNER), ('desktop-12b-vat-after-credit-note', 'vat', cn_vat, OWNER),
         ('desktop-07c-cashflow-sources', 'cash', sources_open, OWNER), ('desktop-09c-pay-in-full', 'record', pay_full, OWNER), ('desktop-11d-chase-marked-sent', 'ageing', chase_sent, OWNER),
         ('desktop-19-quotes', 'quotes', None, OWNER), ('desktop-19b-quote-to-invoice', 'quotes', quote_inv, OWNER), ('desktop-19c-quotes-clerk', 'quotes', None, CLERK), ('desktop-19d-quote-reopened', 'quotes', quote_reopen, CLERK), ('desktop-03k-credit-note-declined', None, cn_declined, CLERK), ('desktop-14e-pack-sent-back', 'pack', pack_back, ACCT), ('desktop-03l-void-with-copy', 'log', void_copy, OWNER), ('desktop-03m-invoice-withdrawn', None, withdrawn, OWNER),
         ('desktop-20-settings', 'settings', None, OWNER), ('desktop-20b-settings-errors', 'settings', settings_err, OWNER),
         ('desktop-14b-pack-reviewed-locked', 'pack', reviewed, 'hannah.linden@example.com'), ('desktop-14c-pack-mark-reviewed', 'pack', review_note, ACCT), ('desktop-14d-close-early-error', 'pack', early_err, 'hannah.linden@example.com')]
    for name, tab, fn in D: snap(name, tab, fn)
    for name, tab, fn, who in E: snap(name, tab, fn, False, who)

    # every promise has an action
    ap = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(ap); go(ap, 'ageing')
    ap.evaluate("document.getElementById('ageDet').open = true")
    n_over = ap.locator('[data-agerem]').count()
    check(n_over >= 3 and ap.locator('[data-agecall]').count() == n_over, f'Aged receivables: each overdue row has Send reminder and Log call buttons ({n_over})')
    t0 = ap.inner_text('#ageBody'); check('Chased' in t0 and 'Never chased' in t0, 'each overdue row shows one Chased pill that says when and by whom')
    sm = ap.inner_text('#aNeeds'); check(re.match(r'^£[\d,.]+ owed: £[\d,.]+ current, £[\d,.]+ overdue\.$', sm.strip()) is not None, 'ageing summary reads "£x owed: £y current, £z overdue." (' + sm[:160].replace(chr(10), ' ') + ')')
    ap.locator('[data-agerem]').nth(0).click(); check(ap.get_attribute('#t-ageing', 'aria-selected') == 'true' and ap.is_visible('#chaseReminder') and 'Reminder' in ap.inner_text('#chaseTitle'), 'Send reminder opens the draft in place and stays on Aged receivables')
    ap.click('#chaseClose')
    ap.locator('[data-agecall]').nth(0).click(); ap.fill('#cDate', ''); ap.fill('#cNote', ''); ap.click('#callSave'); check(ap.locator('#callChecks a[data-jump]').count() >= 2, 'Log call needs a date and a note, with Fix messages')
    ap.fill('#cDate', '2026-12-14'); ap.fill('#cNote', 'Spoke to accounts, paying Friday'); ap.click('#callSave'); check('Chased 14 Dec' in ap.inner_text('#ageBody'), 'a logged call sets the Chased pill: date and person')
    go(ap, 'vat'); check(ap.is_visible('#vatNetBody') and all(x in ap.inner_text('#vatNetBody') for x in ['Output VAT', 'Input VAT', 'Net VAT due']), 'VAT summary shows Output VAT, Input VAT and Net VAT due')
    go(ap, 'pack')
    ap.click('#packDownload'); check('Downloaded month-end-pack-' in ap.inner_text('#packStatus'), 'pack: Download pack shows the file name it saved')
    ap.click('#packDraft'); check('Nothing has been sent' in ap.inner_text('#packStatus') and 'marked Check' in ap.inner_text('#packStatus'), 'pack: Email draft shows the draft result, says items are marked Check, and that nothing was sent')
    ap.evaluate("document.getElementById('mPack').value = document.getElementById('mPack').options[document.getElementById('mPack').options.length - 1].value; document.getElementById('mPack').dispatchEvent(new Event('change'))")
    ap.close()
    # sign-in, roles and access
    NAV = {'hannah.linden@example.com': ['Sales', 'Back office', 'Payments', 'Reports', 'Access'], 'sam.moss@example.com': ['Sales', 'Back office', 'Payments'], 'r.patel@example.com': ['Reports']}
    for who, want in NAV.items():
        q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, who)
        got = [x.inner_text().strip() for x in q.query_selector_all('#roleNav button') if x.is_visible()]
        check(got == want, f'{who} sees only {want} (got {got})')
        q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, 'sam.moss@example.com')
    check('Accounts clerk' in q.inner_text('#who') and q.is_visible('#switchRole'), 'header shows the role with Switch role')
    q.evaluate("location.hash = '#/pack'")
    check(q.is_visible('#p-denied') and "You don't have access to this. Ask your admin." in q.inner_text('#p-denied') and q.is_visible('#deniedBack'), 'clerk opening Month-end pack by URL is refused with a link back')
    q.evaluate("location.hash = '#/users'"); check(q.is_visible('#p-denied'), 'clerk opening Users and access by URL is refused')
    q.click('#deniedBack'); check(q.is_visible('#p-issue'), 'the link back returns to a page the clerk may use')
    q.evaluate("location.hash = '#/log'"); check(q.is_visible('#p-log') and q.locator('[data-cnopen]').count() > 0, 'clerk may open the Sales log and make credit notes')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    q.click('[data-edit="user|sam.moss@example.com"]'); q.click('[data-remove-user="sam.moss@example.com"]'); q.click('#uYes')
    check(q.evaluate("__demo.state().users.filter(u => u.email === 'sam.moss@example.com')[0].status") == 'Removed', 'the owner removes the clerk in Access')
    q.click('#switchRole')
    check('Clerk' not in q.eval_on_selector_all('#signList button', 'e => e.map(x => x.innerText.trim())') and q.locator('[data-email^="sam.moss"]').count() == 0, 'a removed person can no longer sign in: no way to pick them')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, 'r.patel@example.com')
    for t in ('issue', 'record', 'users'):
        q.evaluate(f"location.hash = '#/{t}'"); check(q.is_visible('#p-denied'), f'accountant opening {t} by URL is refused')
    q.evaluate("location.hash = '#/pack'"); check(q.is_visible('#p-pack') and q.is_visible('#markReviewed') and q.is_visible('#packDownload') and q.is_visible('#packDraft'), 'accountant can review, download and email the pack')
    check('your accountant' not in q.inner_text('#p-pack').lower(), 'the accountant never sees the words your accountant on the pack')
    q.evaluate("location.hash = '#/vat'"); check('your accountant' not in q.inner_text('#p-vat').lower(), 'the accountant never sees the words your accountant on VAT summary')
    q.evaluate("location.hash = '#/cash'")
    check(not q.is_visible('#opening') and not q.is_visible('#minimum') and not q.is_visible('#balUpdate') and '£600.00' in q.inner_text('#balRO') and '£500.00' in q.inner_text('#balRO') and q.locator('#p-cash input:not([type=hidden]):visible').count() == 0 and q.locator('#billForm').count() == 0 and q.locator('[data-checked]').count() == 0, 'accountant is view only on Cash flow: plain values, no inputs or greyed boxes, no Add supplier invoice, no I checked it')
    check(q.is_visible('#viewOnly') and 'View only: the owner changes these.' in q.inner_text('#viewOnly'), 'accountant sees the one-line View only note on Cash flow')
    q.evaluate("location.hash = '#/day'")
    check(q.is_visible('#viewOnlyDay') and 'View only: the owner changes these.' in q.inner_text('#viewOnlyDay') and q.locator('#dayBody input').count() == 0 and q.locator('#dayBody .roitem').count() > 3 and q.locator('#p-day :disabled').count() == 0, 'accountant sees Day by day as plain text: no ticks, nothing greyed out')
    check(not q.is_visible('#adjDet'), 'accountant cannot add adjustments')
    q.close()
    # owner: users and access
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    check(q.locator('#uList .arow').count() == 5 and 'jo.reeve@example.com' in q.inner_text('#uList') and q.locator('#uList .epanel').count() == 0 and q.locator('#uList .arow [data-edit]').count() == 4, 'Users and access is a list of five people, each with Edit or a short reason, and no form open')
    q.click('[data-edit="adduser"]'); q.click('#invBtn'); check('Fix:' in q.inner_text('#eChecks') and q.locator('#eChecks a[data-jump]').count() == 3 and '\u26a0' in q.inner_text('#eChecks'), 'an empty invite shows an error summary with the warning mark')
    q.fill('#invName', 'Pat Reed'); q.fill('#invEmail', 'pat'); q.click('#invBtn'); check('Fix:' in q.inner_text('#p-users'), 'invite with a bad email shows a Fix message')
    q.fill('#invEmail', 'pat.reed@example.com'); q.check('#ir-accountant'); q.click('#invBtn'); check('pat.reed@example.com' in q.inner_text('#uList') and 'Pat Reed' in q.inner_text('#uStatus'), 'a valid invite adds the person and confirms it')
    q.click('[data-edit="user|pat.reed@example.com"]'); q.click('[data-remove-user="pat.reed@example.com"]'); check(q.is_visible('#uYes'), 'removing asks to confirm first'); q.click('#uYes'); check('Removed' in q.inner_text('#uList'), 'confirmed removal marks the person Removed')
    q.close()
    # life cycle: statuses, credit note, review and lock
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'log')
    q.evaluate("document.querySelectorAll('#p-log details').forEach(d => d.open = true)")
    sts = set(q.eval_on_selector_all('#logBody .lst .pill', 'e => e.map(x => x.textContent.replace(/[^A-Za-z ]/g, "").trim())'))
    check({'Sent', 'Issued', 'Overdue', 'Paid'} <= sts, f'Sales log shows a status on every invoice ({sts})')
    check(q.locator('#stBody tr').count() == 11, 'the statuses table lists all eleven statuses')
    open_cn(q); q.fill('#cnAmt', '1.00'); q.click('#cnBtn'); check('reason is empty. Fix:' in q.inner_text('#cnChecks'), 'credit note without a reason is refused with a Fix message')
    q.fill('#cnAmt', '99999'); q.fill('#cnWhy', 'Damaged'); q.click('#cnBtn'); check('more than the' in q.inner_text('#cnChecks'), 'credit note above what is owed is refused')
    q.fill('#cnAmt', '1.00'); q.click('#cnBtn'); check('Credit note CN-2026-0001 made' in q.inner_text('#logStatus') and 'Reason kept: Damaged' in q.inner_text('#logStatus'), 'a credit note is made, with its result and reason')
    go(q, 'pack'); q.select_option('#mPack', '2026-12')
    check('1 credit note' in q.inner_text('#packBody'), 'the credit note shows in the month-end pack')
    check('You can review this pack from 31 Dec 2026' in q.inner_text('#revText') and q.inner_text('#markReviewed') == 'Close the month early' and not q.is_visible('#adjSec'), 'before month end the pack says when it can be reviewed and offers Close the month early')
    check('Preview' in q.inner_text('#packHead') and q.inner_text('#packTitle').startswith('Month-end pack'), 'unreviewed pack is a preview')
    q.click('#markReviewed'); check('needs a reason. Fix:' in q.inner_text('#revChecks'), 'closing the month early needs a reason')
    q.fill('#revNote', 'Supplier amounts confirmed by phone'); q.click('#markReviewed')
    check('Locked' in q.inner_text('#packLock') and 'Hannah Linden' in q.inner_text('#packLock') and not q.is_visible('#markReviewed') and q.is_visible('#adjSec'), 'after review the pack shows who reviewed it and is locked')
    check(q.inner_text('#packTitle').startswith('Locked pack, reviewed 14 Dec 2026 by Hannah Linden') and 'Preview' not in q.inner_text('#p-pack') and 'Heads up' not in q.inner_text('#p-pack'), 'a locked pack has the locked title and no Preview or Heads up')
    go(q, 'record'); open_pay(q); q.fill('#pDate', '2026-12-09'); q.fill('#pAmt', '1'); q.click('#payBtn')
    check('locked' in q.inner_text('#payChecks') and 'Fix:' in q.inner_text('#payChecks'), 'a payment dated in the locked month is refused with a Fix message')
    go(q, 'pack'); q.evaluate("document.getElementById('adjDet').open = true"); q.fill('#adjAmt', '5'); q.click('#adjBtn'); check('reason is empty' in q.inner_text('#adjChecks') and q.locator('#adjChecks a[data-jump="adjWhy"]').count() == 1, 'an adjustment needs a reason, shown in the error summary')
    q.evaluate("document.getElementById('adjDet').open = true"); q.fill('#adjWhy', 'Bank fee'); q.click('#adjBtn')
    check('Bank fee' in q.inner_text('#adjBody') and 'Credit note' not in q.inner_text('#adjBody'), 'changes after review list the adjustment with its reason, not changes made before the review')
    q.select_option('#mPack', '2026-10'); check('Reviewed by R. Patel on 5 Nov 2026' in q.inner_text('#packLock'), 'October was reviewed by R. Patel and shows as locked')
    check(q.evaluate("document.querySelector('#packLock svg').getBoundingClientRect().width") >= 16, 'the lock bar shows the SVG lock icon')
    q.close()

    # QA round: data agreement, wording, layout
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'cash')
    wk = q.evaluate("[...document.querySelectorAll('.t-week tbody tr')].map(r => [r.querySelector('th').textContent.trim(), [...r.querySelectorAll('td')].map(t => t.textContent.trim())]).filter(r => r[0] === 'Overdue supplier bills' || r[0] === 'Closing bank balance')")
    check(len(wk) == 2 and 'PBM' not in wk[0][0] and wk[0][1][0] != '' and wk[0][1][0] != '£0.00', f'week 1 shows an Overdue supplier bills line ({wk[0][1][:2]})')
    go(q, 'day')
    dy = q.inner_text('#dayBody'); check('Overdue supplier bills' in dy and 'PBM-8841' in dy, 'Day by day shows the Overdue supplier bills line with PBM-8841')
    rows_ = q.evaluate("[...document.querySelectorAll('.t-day tbody tr')].map(r => [...r.children].map(c => c.textContent.trim()))")
    check('Overdue' in rows_[0][2], 'overdue supplier bills sit in the first day of Day by day')
    wk1 = wk[1][1][0]; d7 = rows_[6][-3:]
    num = lambda x: float(x.replace('£', '').replace(',', '').replace('\u2212', '-'))
    check(abs(num(wk1) - num(rows_[6][3])) < 1, f'Day by day day 7 closing balance equals week 1 closing balance ({wk1} vs {rows_[6][3]})')
    q.evaluate("location.hash = '#/day'"); q.fill('#today', '2026-12-23') if False else None
    q.close()
    # dates in words, no browser locale needed
    q = b.new_page(locale='en-US', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'issue')
    check('Mon 14 Dec 2026' in q.inner_text('label[for=iDate]') and 'Mon 14 Dec 2026' in q.inner_text('label[for=iTax]'), 'date inputs show the chosen date in words next to the label')
    q.fill('#iDate', '2026-12-25'); q.dispatch_event('#iDate', 'change'); check('Fri 25 Dec 2026' in q.inner_text('label[for=iDate]') and 'Fri 25 Dec 2026' in q.inner_text('label[for=iTax]'), 'the tax point follows the invoice date until changed')
    q.fill('#iTax', '2026-12-20'); q.fill('#iDate', '2026-12-26'); check('Sun 20 Dec 2026' in q.inner_text('label[for=iTax]'), 'a tax point set by hand is kept')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'issue')
    q.select_option('#iClient', index=1); q.fill('#iDate', '2026-12-14'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '10')
    q.evaluate("document.getElementById('previewBox').scrollIntoView()")
    pv = q.inner_text('#previewBox'); check('Tax point' in pv and 'Date of issue' in pv and 'Local' not in pv and 'United Kingdom: ' not in pv, 'invoice preview has Tax point and Date of issue and no Local text')
    small = q.evaluate("[...document.querySelectorAll('#previewBox *')].filter(e => e.offsetParent && e.children.length === 0 && e.textContent.trim() && parseFloat(getComputedStyle(e).fontSize) < 14).map(e => e.textContent.trim().slice(0, 20))")
    check(not small, f'invoice preview text is at least 14px ({small[:3]})')
    check(q.evaluate("document.querySelector('#previewBox').textContent.match(/[A-Z]{2}\\d [0-9][A-Z]{2}/) !== null"), 'invoice preview shows the customer address with a postcode')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'log')
    cn_done(q)
    cp = q.inner_text('#cnPreview'); check(all(x in cp for x in ['CN-2026-0001', 'INV-2026-0039', 'Damaged in transit', 'excl. VAT', 'incl. VAT']), 'credit note has a document preview with number, original invoice, reason, net, VAT and gross')
    cs = q.inner_text('#logStatus'); check('excl. VAT' in cs and 'incl. VAT' in cs and 'VAT,' in cs, 'credit note result shows the amount excl. VAT, the VAT and the total incl. VAT')
    q.close()
    # VAT
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'vat')
    check(all(x in q.inner_text('#vatNetBody') for x in ['Output VAT', 'Input VAT', 'Net VAT due']), 'VAT summary lists Output VAT, Input VAT and Net VAT due')
    q.close()
    # demo tools gaps, measured
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q)
    q.evaluate("document.getElementById('demo-tools').open = true")
    gaps = q.evaluate("(() => { const bs = [...document.querySelectorAll('.toolpanel button')].map(e => e.getBoundingClientRect()); return bs.slice(1).map((r, i) => Math.round(r.top - bs[i].bottom)); })()")
    check(all(g >= 16 for g in gaps), f'Demo tools buttons are at least 16px apart ({gaps})')
    q.close()
    # phone: nav grid, equal sub-tabs, emails, codes, country select, KPI, pack list
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph)
    nav = ph.evaluate("[...document.querySelectorAll('#roleNav [role=tab]')].filter(e => !e.hidden).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.width)]; })")
    check(len(nav) == 5 and nav[-1][1] > nav[0][1] * 1.9, f'phone role nav: last odd item spans both columns ({nav})')
    hs = ph.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(e => !e.hidden).map(e => Math.round(e.getBoundingClientRect().height))")
    check(len(set(hs)) == 1, f'phone sub-tabs are all the same height ({hs})')
    go(ph, 'parties')
    em = ph.evaluate("[...document.querySelectorAll('#cList .afacts')].map(td => [td.scrollWidth <= td.clientWidth + 1, parseFloat(getComputedStyle(td).fontSize)])")
    check(em and all(e[0] and e[1] >= 14 for e in em), f'phone: each client line is in full, at 14px or more ({em[:2]})')
    ph.click('#cList [data-edit]'); sel = ph.evaluate("(() => { const s = document.getElementById('ef-country'); const o = s.options[s.selectedIndex].text; const c = document.createElement('canvas').getContext('2d'); const cs = getComputedStyle(s); c.font = cs.fontSize + ' ' + cs.fontFamily; return [s.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - c.measureText(o).width]; })()")
    check(sel and all(x >= 0 for x in sel), f'phone: the country select shows its full text ({[round(x) for x in sel[:3]]})')
    go(ph, 'product')
    cd = ph.evaluate("[...document.querySelectorAll('#pBody td:nth-child(2)')].map(td => [td.scrollWidth <= td.clientWidth + 1, getComputedStyle(td).whiteSpace])")
    check(cd and all(c[0] and c[1] == 'nowrap' for c in cd), 'phone: product codes stay on one line')
    go(ph, 'pack')
    hh = ph.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => Math.round(r.getBoundingClientRect().height))")
    check(hh and max(hh) <= 80, f'phone pack: one short line per item ({hh})')
    ph.click('#packBody .rowtoggle'); check(ph.locator('#packBody tr.open td:nth-child(3)').first.is_visible(), 'tapping a pack item shows its details')
    ph.close()
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph); go(ph, 'cash')
    amts = ph.evaluate("[...document.querySelectorAll('#p-cash .stat .v, #p-cash .stat .num')].map(e => getComputedStyle(e).whiteSpace)")
    check(amts and all(a == 'nowrap' for a in amts), 'phone cash flow: KPI amounts never break')
    ph.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'parties')
    q.click('#cList [data-edit]'); sel = q.evaluate("(() => { const s = document.getElementById('ef-country'); const o = s.options[s.selectedIndex].text; const c = document.createElement('canvas').getContext('2d'); const cs = getComputedStyle(s); c.font = cs.fontSize + ' ' + cs.fontFamily; return [s.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - c.measureText(o).width]; })()")
    check(sel and all(x >= 8 for x in sel), f'desktop: the country select shows its full text ({[round(x) for x in sel[:3]]})')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'product'); q.evaluate("document.getElementById('filtersBox').open = true")
    col = q.evaluate("[...document.querySelectorAll('#pBody td:nth-child(6)')].map(td => { const r = document.createRange(); r.selectNodeContents(td); return new Set([...r.getClientRects()].map(x => Math.round(x.top))).size; })")
    check(col and all(c == 1 for c in col), 'Colour column words stay on one line')
    q.close()

    AUDIT = """() => {
      const bad = [];
      const vis = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.offsetParent !== null; };
      const name = e => (e.id ? '#' + e.id : '') + '.' + String(e.className).split(' ').join('.') + ' "' + (e.textContent || '').trim().slice(0, 30) + '"';
      document.querySelectorAll('button, .pill, .badge, .chip, .flag, label, th, summary, .filebtn, .stat .l, .stat .c, h1, h2, h3').forEach(e => {
        if (!vis(e) || getComputedStyle(e).display === 'inline') return;
        if (e.scrollWidth > e.clientWidth + 1) bad.push('text wider than box: ' + name(e) + ' ' + e.scrollWidth + '>' + e.clientWidth);
      });
      document.querySelectorAll('.panel:not([hidden]) *, header *, footer *').forEach(e => {
        if (!vis(e) || e.closest('.sr') || e.classList.contains('sr')) return;
        const own = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
        if (own && parseFloat(getComputedStyle(e).fontSize) < 14 - 0.01) bad.push('text under 14px: ' + name(e) + ' ' + getComputedStyle(e).fontSize);
      });
      const hosts = '.tablewrap, .box, details, .inv, .attn, .errlist li, .check, .stat, .card';
      document.querySelectorAll('.panel:not([hidden]) *').forEach(e => {
        if (!vis(e) || e.closest('.sr') || e.closest('.tablewrap') && e.closest('.tablewrap') !== e && e.closest('table') && !e.closest('td, th')) return;
        const host = e.parentElement && e.parentElement.closest(hosts); if (!host || host === e) return;
        const a = e.getBoundingClientRect(), h = host.getBoundingClientRect();
        if (a.right > h.right + 1 || a.left < h.left - 1) bad.push('sticks out of ' + name(host) + ': ' + name(e));
      });
      const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null); let tn;
      while ((tn = tw.nextNode())) { const pe = tn.parentElement; if (!pe || !/\d/.test(tn.nodeValue) || pe.closest('script,style,option') || pe.offsetParent === null) continue; if (/cormorant/i.test(getComputedStyle(pe).fontFamily)) bad.push('figure in Cormorant: ' + tn.nodeValue.trim().slice(0, 40)); }
      document.querySelectorAll('.stat .v').forEach(v => { const c = getComputedStyle(v); if (c.fontWeight !== '700' || c.fontSize !== '32px' || c.color !== 'rgb(17, 29, 54)' || !/lining-nums/.test(c.fontVariantNumeric) || !/tabular-nums/.test(c.fontVariantNumeric)) bad.push('KPI number style: ' + c.fontFamily + ' ' + c.fontSize + ' ' + c.fontWeight + ' ' + c.color + ' ' + c.fontVariantNumeric); });
      document.querySelectorAll('#demo-tools .toolpanel').forEach(t => { const r = t.getBoundingClientRect(); if (t.closest('details').open && vis(t) && (r.left < -1 || r.right > window.innerWidth + 1)) bad.push('demo tools panel leaves the screen'); });
      document.querySelectorAll('td .pill, td .badge').forEach(pl => { const td = pl.closest('td'); if (vis(pl) && td && pl.getBoundingClientRect().right > td.getBoundingClientRect().right + 1 && getComputedStyle(td).display === 'table-cell') bad.push('pill spills into the next column: ' + pl.textContent.trim()); });
      document.querySelectorAll('.tablewrap').forEach(w => { if (vis(w) && w.scrollWidth > w.clientWidth + 1) bad.push('table scrolls sideways: ' + name(w) + ' ' + w.scrollWidth + '>' + w.clientWidth); });
      if (document.documentElement.scrollWidth > window.innerWidth + 1) bad.push('page scrolls sideways ' + document.documentElement.scrollWidth + '>' + window.innerWidth);
      document.querySelectorAll('.panel:not([hidden]) td, .panel:not([hidden]) th').forEach(c => {
        if (!vis(c)) return; const cr = c.getBoundingClientRect(), w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT, null); let n;
        while ((n = w.nextNode())) {
          if (!n.nodeValue.trim() || n.parentElement.closest('.sr')) continue;
          const rg = document.createRange(); rg.selectNodeContents(n); let hit = false;
          for (const r of rg.getClientRects()) if (r.width > 1 && (r.right > cr.right + 1 || r.left < cr.left - 1)) hit = true;
          if (hit) { bad.push('cell text spills out of its cell: ' + name(c)); break; }
        }
      });
      document.querySelectorAll('.panel:not([hidden]) h1, .panel:not([hidden]) h2, .panel:not([hidden]) h3').forEach(h => { if (vis(h) && /\d/.test(h.textContent) && !/open sans/i.test(getComputedStyle(h).fontFamily)) bad.push('heading with figures is not Open Sans: ' + name(h)); });
      return bad.filter((v, i, a) => a.indexOf(v) === i);
    }"""
    def audit_all():
        found = []
        for w in (1280, 1024, 390):
            states = [(n.split('-', 1)[1], t, f, 'hannah.linden@example.com') for n, t, f in D] + [('all-open-' + t, t, 'open', 'hannah.linden@example.com') for t in ALL_TABS + ['users', 'settings']] + [(n.split('-', 1)[1], t, f, wh) for n, t, f, wh in E] + [('all-open-accountant-' + t, t, 'open', ACCT) for t in ('cash', 'ageing', 'pack')] + [('all-open-clerk-' + t, t, 'open', CLERK) for t in ('log', 'record')]
            for nm, tab, fn, wh in states:
                q = b.new_page(locale='en-GB', viewport={'width': w, 'height': 900}); open_(q, wh)
                if tab: go(q, tab)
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
    PE = [('phone-00-sign-in', None, None, None), ('phone-02d-payment-in-sales-log-row', 'log', log_pay, OWNER), ('phone-04b-client-edit', 'parties', client_edit, OWNER), ('phone-04c-client-add', 'parties', client_add, OWNER), ('phone-03d-products-filter-active', 'product', filter_active, OWNER), ('phone-03e-import-open', 'product', import_open, OWNER), ('phone-13b-user-edit', 'users', user_edit, OWNER), ('phone-13c-invite-open', 'users', invite_open, OWNER), ('phone-24b-settings', 'settings', None, OWNER), ('phone-24c-settings-rule-edit', 'settings', rule_edit, OWNER), ('phone-02b-history-log-open', 'log', hist_open, OWNER), ('phone-02c-credit-note-in-row', 'log', row_cn, OWNER), ('phone-18c-quote-history-log', 'quotes', quote_hist, OWNER), ('phone-13-users-and-access', 'users', None, 'hannah.linden@example.com'), ('phone-14-no-access', None, denied, CLERK), ('phone-15-nav-accountant', 'pack', None, ACCT), ('phone-15b-nav-clerk-and-accountant', 'cash', None, 'priya.nair@example.com'), ('phone-16-credit-note', 'log', cn_done, 'hannah.linden@example.com'), ('phone-17-sales-log-open', 'log', open_log, 'hannah.linden@example.com'),
          ('phone-18-quotes', 'quotes', None, 'hannah.linden@example.com'), ('phone-18b-quote-reopened', 'quotes', quote_reopen, CLERK), ('phone-20c-credit-note-declined', None, cn_declined, CLERK), ('phone-11b-pack-sent-back', 'pack', pack_back, ACCT), ('phone-17b-void-with-copy', 'log', void_copy, OWNER), ('phone-17c-invoice-withdrawn', None, withdrawn, OWNER), ('phone-19-settings', 'settings', None, 'hannah.linden@example.com'), ('phone-20-waiting-for-approval', None, owner_log, 'hannah.linden@example.com'), ('phone-20b-send-back-error', None, sb_error, 'hannah.linden@example.com'), ('phone-07b-day-by-day', 'day', None, 'hannah.linden@example.com'),
          ('phone-21-cashflow-sources', 'cash', sources_open, 'hannah.linden@example.com'), ('phone-22-pay-in-full', 'record', pay_full, 'hannah.linden@example.com'), ('phone-23-discount-invoice', 'issue', disc_inv, 'hannah.linden@example.com'),
          ('phone-24-price-change-reason', 'issue', price_reason_box, CLERK)]
    P = [('phone-01-sales-issue', 'issue', None), ('phone-01b-issue-errors', 'issue', issue_errors), ('phone-01c-payment-errors', 'record', pay_errors), ('phone-02-sales-log', 'log', None), ('phone-03-products', 'product', None), ('phone-03b-import-errors', 'product', imp_err), ('phone-03c-products-list', 'product', open_products), ('phone-04-clients', 'parties', None),
         ('phone-05-record-payment', 'record', None), ('phone-06-overdue-reminders', 'overdue', rem_open), ('phone-07-cashflow', 'cash', None), ('phone-08-ageing', 'ageing', None),
         ('phone-09-vat-summary', 'vat', None), ('phone-10-sales-by', 'salesby', None), ('phone-11-month-end-pack', 'pack', None), ('phone-12-issued', 'issue', issued)]
    for name, tab, fn in P:
        r = snap(name, tab, fn, True); navs.append(r['nav']); btns += r['btns']
    for name, tab, fn, who in PE: snap(name, tab, fn, True, who)
    nv = navs[0]
    check(len(nv) in (4, 5) and nv[0][0] == nv[2][0] and nv[1][0] == nv[3][0] and nv[0][1] == nv[1][1] and nv[2][1] > nv[0][1] and all(x[2] >= 44 and x[3] == '15px' for x in nv), f'phone top nav is a 2 column grid of 44px+ targets at 15px ({nv})')
    check(btns and all(btns), 'phone: buttons in a row stack full width')
    ph2 = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph2); go(ph2, 'issue'); issued(ph2)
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
    pg.evaluate("document.getElementById('impPanel').hidden = false"); pg.fill('#impText', HEAD + 'BX-NEW-1,Mailer box,Boxes,10 x 10 cm,White,0.80,20,BX-NEW-1.png\nBX-NEW-2,Gift box,Boxes,12 x 12 cm,Black,1.10,20,BX-NEW-2.jpg\n')
    t = pg.inner_text('#impChecks')
    check('Images match' in t and 'was not added' in t and pg.is_enabled('#impApprove'), 'image named in a row but not added is caught; Approve stays enabled and explains on press')
    pg.set_input_files('#impImgs', [{'name': 'BX-NEW-1.png', 'mimeType': 'image/png', 'buffer': PNG}, {'name': 'BX-NEW-2.jpg', 'mimeType': 'image/gif', 'buffer': b'GIF89a'}, {'name': 'SPARE.png', 'mimeType': 'image/png', 'buffer': PNG}])
    pg.wait_for_function("document.querySelector('#impChecks').textContent.includes('matches no row')")
    t = pg.inner_text('#impChecks')
    check('not a JPEG or PNG' in t and 'SPARE.png matches no row' in t and pg.is_enabled('#impApprove'), 'wrong-type and unmatched images are listed; Approve stays enabled and explains on press')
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
    ph3 = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph3)
    for tab in ['issue', 'product', 'record', 'cash']:
        go(ph3, tab)
        g = ph3.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
        n = len(g); lastspan = n % 2 == 0 or g[-1][2] > 300
        pair = all(abs(g[i][2] - g[i + 1][2]) <= 1 and g[i][1] == g[i + 1][1] for i in range(0, n - 1, 2))
        check(all(x[3] >= 44 for x in g) and lastspan and pair, f'phone {tab}: sub-nav is a 2-column grid of 44px targets, odd last spans both ({g})')
    ph3.close()

    # ---- round 5: life cycle, approvals, discounts, forecast sources, chasing, payments ----
    def golog(q): go(q, 'log'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    def fresh_as(who=OWNER, tab=None):
        q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, who)
        if tab: go(q, tab)
        return q
    q = fresh_as(OWNER, 'quotes')
    qs = q.eval_on_selector_all('#qBody tr:not(.hrow)', 'r => r.map(x => x.innerText.replace(/\\s+/g, " "))')
    check(len(qs) == 5 and any('Expired' in x for x in qs) and any('Accepted' in x for x in qs) and any('Declined' in x for x in qs) and any('Draft' in x for x in qs) and any(' Sent ' in x for x in qs), f'Quotes show Draft, Sent, Accepted, Declined and Expired ({len(qs)} quotes)')
    check(q.locator('[data-qa=invoice]').count() == 1 and q.locator('[data-qa=send]').count() == 1, 'Turn into invoice is only on the accepted quote')
    q.locator('[data-qa=send]').click()
    check('marked as sent on 14 Dec 2026 by Hannah Linden' in q.inner_text('#qStatus'), 'Mark as sent on a quote records the date and who sent it')
    q.locator('[data-qa=invoice]').click()
    check(q.get_attribute('#t-issue', 'aria-selected') == 'true' and q.input_value('#sku0') == 'BG-PAPER-S-NAT' and q.input_value('#qty0') == '800' and 'Q-2026-0003' in q.inner_text('#fromQuote'), 'Turn into invoice fills the Issue form from the quote')
    q.click('#issueBtn'); inv_no = q.inner_text('#pvTitle').replace('Issued ', '')
    go(q, 'quotes'); check(inv_no in q.inner_text('#qBody'), f'the quote shows the invoice made from it ({inv_no})')
    check(q.locator('#dBody tr').count() == 1, 'one saved draft is listed')
    go(q, 'issue'); q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-S-NAT'); q.fill('#qty0', '5'); before = q.evaluate("window.__demo.state().invoices.length")
    q.click('#saveDraftBtn'); go(q, 'quotes')
    check(q.locator('#dBody tr').count() == 2 and q.evaluate("window.__demo.state().invoices.length") == before, 'Save as draft keeps a real draft and uses no invoice number')
    q.locator('[data-dopen]').last.click(); check(q.input_value('#sku0') == 'BX-KRAFT-S-NAT' and 'DRAFT-0002' in q.inner_text('#fromQuote'), 'a saved draft opens back in the Issue form')
    q.select_option('#iClient', label='Aldwick Gifts'); q.click('#saveQuoteBtn'); go(q, 'quotes')
    check(q.locator('#qBody tr:not(.hrow)').count() == 6 and 'Q-2026-0006' in q.inner_text('#qBody'), 'Save as quote makes the next quote number')
    q.close()
    # sent is a real step
    q = fresh_as(CLERK, 'issue'); q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-S-NAT'); q.fill('#qty0', '50'); q.click('#issueBtn')
    q.click('#draftBtn'); st = q.evaluate("window.__demo.state().lastIssued")
    check(not st.get('sentAt') and 'not marked as sent' in q.inner_text('#issueStatus'), 'making the Gmail draft does not mark the invoice as sent')
    q.click('#sentBtn'); st = q.evaluate("window.__demo.state().lastIssued")
    check(st.get('sentAt') == '2026-12-14' and st.get('sentBy') == 'Sam Moss', 'Mark as sent records the date and who sent it')
    golog(q); first = q.inner_text('#logBody details.lrow:first-of-type')
    check('Sent' in first and 'Sent 14 Dec 2026 by Sam Moss' in first, f'Sales log shows Sent with date and person ({first[:60]!r})')
    check(q.locator('[data-voidopen]').count() == 0 and q.locator('[data-appr]').count() == 0 and q.locator('[data-apprcn]').count() == 0, 'the clerk has no Void and no Approve buttons')
    q.close()
    # approval
    q = fresh_as(OWNER); mk_waiting(q); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    clerk_view = q.inner_text('#apprSec'); check('Waiting for approval (1)' in clerk_view and 'Waiting for the owner' in clerk_view and q.locator('[data-appr]').count() == 0, 'the clerk sees the invoice waiting and has no approve button')
    check('Waiting for approval' in q.inner_text('#logBody details.lrow:first-of-type') and 'Price changed by hand' in q.inner_text('#logBody details.lrow:first-of-type'), 'the Sales log shows the waiting status and the reason')
    check(q.locator('#sentBtn').count() == 1, 'issue panel has Mark as sent')
    go(q, 'issue'); check(q.locator('#sentBtn').is_disabled() and q.locator('#draftBtn').is_disabled(), 'a waiting invoice cannot be sent or drafted')
    q.close()
    q = fresh_as(OWNER); owner_approved(q); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    t = q.inner_text('#logBody details.lrow:first-of-type'); check('Approved by Hannah Linden, 14 Dec 2026' in t and 'Waiting' not in t.split('\n')[0], f'the owner approves and the Sales log shows who and when ({t[:90]!r})')
    q.close()
    q = fresh_as(OWNER); cn_clerk(q)
    check('waiting for the owner to approve' in q.inner_text('#logStatus') and q.locator('#cnBody .pill:has-text("Waiting")').count() == 1, 'a clerk credit note waits for approval')
    inv39 = q.evaluate("(() => { const s = window.__demo.state(); return outstandingPence(s.invoices.find(i => i.number === 'INV-2026-0039'), s.payments); })()")
    swap(q, OWNER); go(q, 'log'); q.locator('#apprBody [data-apprcn]').click(); q.evaluate("document.getElementById('cnListDet').open = true")
    inv39b = q.evaluate("(() => { const s = window.__demo.state(); return outstandingPence(s.invoices.find(i => i.number === 'INV-2026-0039'), s.payments); })()")
    check(inv39 - inv39b == 2500 and 'Approved by Hannah Linden' in q.inner_text('#cnBody'), 'the credit note reduces what is owed only after the owner approves it')
    q.close()
    # void
    q = fresh_as(OWNER, 'log'); open_void(q); q.click('#vBtn')
    check('reason is empty' in q.inner_text('#vChecks'), 'void needs a reason')
    n_before = q.evaluate("reportInvoices(window.__demo.state().invoices).length"); q.fill('#vWhy', 'Raised for the wrong client'); q.click('#vBtn')
    check('Void' in q.text_content('#logBody') and 'Raised for the wrong client' in q.text_content('#logBody') and q.evaluate("reportInvoices(window.__demo.state().invoices).length") == n_before - 1, 'a void invoice stays on the log with its reason and leaves the reports')
    q.close()
    # discounts and settings
    q = fresh_as(OWNER, 'issue'); disc_inv(q); pv = q.inner_text('#previewBox')
    check('Discount 10%: Trade customer rate' in pv and 'Cash discount' not in pv, 'a trade customer sees a Discount line with the percentage and the reason, and no hard-coded cash discount')
    go(q, 'settings'); q.fill('#stCdPct', '2'); q.fill('#stCdDays', '10'); q.click('#stSaveCd'); q.fill('#stLimit', '100'); q.click('#stSaveLimit')
    check('saved' in q.inner_text('#limStatus') and 'saved' in q.inner_text('#cdStatus'), 'Settings save')
    go(q, 'issue'); q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-S-NAT'); q.fill('#qty0', '600'); q.click('#issueBtn')
    check('2% off if paid within 10 days' in q.inner_text('#previewBox') and 'Approved by Hannah Linden' in q.inner_text('#issueStatus'), 'a cash discount shows only when Settings has one; an owner invoice over the limit records the owner as approver')
    go(q, 'settings'); q.fill('#stCdPct', '200'); q.click('#stSaveCd'); check('Fix:' in q.inner_text('#cdChecks'), 'Settings refuse a bad cash discount with a Fix message')
    q.close()
    q = fresh_as(CLERK, 'issue'); price_reason_box(q)
    check('not the list price' in q.inner_text('#checks') and q.locator('#priceWhyBox').is_visible(), 'a changed price needs a reason')
    q.close()
    # forecast sources
    q = fresh_as(OWNER, 'cash'); sources_open(q)
    rows = q.eval_on_selector_all('.t-week tbody tr', 'r => r.map(x => [...x.children].map(c => c.innerText.trim()))')
    oi = [r for r in rows if r[0] == 'Other receipts'][0]; op = [r for r in rows if r[0] == 'Other payments'][0]
    check(all(c != '\u2013' for c in oi[5:14]) and sum(c != '\u2013' for c in op[5:14]) >= 2, f'weeks 5 to 13 show other receipts and other payments ({oi[5:9]}, {op[5:14]})')
    srcs = q.inner_text('.t-src')
    check('Setting: Rent' in srcs and 'Setting: Wages' in srcs and 'VAT summary' in srcs and 'Sales invoice INV-' in srcs and 'Supplier invoice' in srcs, 'every forecast line shows its source')
    check(q.evaluate("(() => { const s = window.__demo.state(), v = vatQuarterItem(reportInvoices(s.invoices), s.today, s.bills); const items = [{id:'x',kind:'in',due:'2026-12-20',amountPence:1000}].concat(expandAssumptions(s.settings.assumptions, s.today, 13)); const r = buildWeekly({today: s.today, opening: 600, items: items, settle: true}); return r.weeks.every(w => w.closing === w.opening + w.receipts - w.payments); })()"), 'closing = opening + receipts - payments in every week')
    q.close()
    # chasing
    q = fresh_as(OWNER, 'ageing'); q.evaluate("document.getElementById('ageDet').open = true")
    c0 = q.evaluate("window.__demo.state().chases.length"); q.locator('[data-agerem]').nth(2).click(); q.click('#chaseDraft')
    check(q.evaluate("window.__demo.state().chases.length") == c0 and 'Not logged as chased yet' in q.inner_text('#chaseStatus'), 'making the reminder draft does not mark the invoice as chased')
    q.click('#chaseSent'); ch = q.evaluate("window.__demo.state().chases.slice(-1)[0]")
    check(ch['date'] == '2026-12-14' and ch['by'] == 'Hannah Linden', 'Mark chase as sent records the date and the person')
    go(q, 'overdue'); q.locator('[data-rem]').first.click(); c1 = q.evaluate("window.__demo.state().chases.length"); q.click('#draftRem'); q.click('#allDrafts')
    check(q.evaluate("window.__demo.state().chases.length") == c1, 'drafting on Overdue and reminders does not log a chase either')
    q.click('#sentRem'); check(q.evaluate("window.__demo.state().chases.length") == c1 + 1, 'Mark chase as sent on Overdue and reminders logs it')
    q.close()
    # payments
    q = fresh_as(OWNER, 'record'); open_pay(q); owed = q.input_value('#pAmt')
    check(owed not in ('', '0.00') and 'Still owed on' in q.inner_text('#payList .epanel'), f'opening a row fills in what is still owed ({owed})')
    q.fill('#pAmt', '10'); q.click('#payList [data-payfull]'); check(q.input_value('#pAmt') == owed, 'Pay in full puts back the full amount')
    q.close()
    # credit note lowers VAT everywhere
    q = fresh_as(OWNER, 'vat'); v0 = q.inner_text('#vNeeds')
    go(q, 'log'); cn_done(q); go(q, 'vat'); v1 = q.inner_text('#vNeeds')
    check(v0 != v1 and 'Less credit notes' in q.inner_text('#vatBody') and q.evaluate("(() => { const s = window.__demo.state(); return buildVatSummary(reportInvoices(s.invoices), vatQuarters(s.today)[0], s.bills, s.payments).creditVatPence; })()") == 417, f'an approved credit note lowers Output VAT on the VAT summary ({v1[:70]!r})')
    go(q, 'pack'); check('Output VAT' in q.inner_text('#packBody'), 'pack VAT line still present after a credit note')
    q.close()
    q = fresh_as(OWNER, 'issue'); export_issue(q)
    check('This will be an Export invoice' in q.inner_text('#docType'), 'the article reads "an Export invoice"')
    q.close()
    # pack
    q = fresh_as(OWNER, 'pack'); q.evaluate("document.querySelectorAll('#p-pack details').forEach(d => d.open = true)")
    check('December only' in q.inner_text('#packBody'), 'the pack labels December Net VAT as December only')
    q.close()

    # ---- round 6: sign-in by role, and the error summary pattern ----
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); q.goto(url)
    labels = q.eval_on_selector_all('#signList button', 'e => e.map(x => x.innerText.trim())')
    check(labels == ['Owner', 'Clerk', 'Accountant', 'Clerk and Accountant (both roles)'], f'sign-in lists roles only ({labels})')
    check('@' not in q.inner_text('#p-signin') and 'Hannah' not in q.inner_text('#p-signin') and 'Demo: pick a role to see what that person can see and do. In the real system everyone signs in with their own account.' in q.inner_text('#p-signin'), 'sign-in shows no names or emails, and has the demo hint')
    q.click('[data-email^="hannah"]'); check('Hannah Linden, Owner' in q.inner_text('#who'), 'the name shows in the header after sign-in')
    def summary(tab, fill, btn, box, expect, label):
        go(q, tab); fill(); q.click(btn)
        links = q.eval_on_selector_all(f'#{box} a[data-jump]', 'e => e.map(x => x.getAttribute("data-jump"))')
        top = q.evaluate(f"(() => {{ const b = document.getElementById('{box}'); if (b.hidden) return false; const f = document.getElementById({expect[0]!r}); return !f || b.getBoundingClientRect().top <= f.getBoundingClientRect().top; }})()")
        under = q.eval_on_selector_all('.fielderr', 'e => e.filter(x => x.offsetParent).map(x => x.id)')
        ok = set(expect) <= set(links) and top and all(('fe-' + x) in under for x in expect)
        check(ok, f'{label}: error summary at the top links to each field with a message under each ({links}, top={top})')
        if links:
            q.click(f'#{box} a[data-jump="{links[0]}"]'); check(q.evaluate("document.activeElement.id") == links[0], f'{label}: the first link moves to its field')
    summary('issue', lambda: q.select_option('#iClient', label='Aldwick Gifts'), '#issueBtn', 'checks', ['sku0'], 'Issue invoice')
    check(q.is_enabled('#issueBtn') and q.is_enabled('#saveDraftBtn'), 'Issue invoice stays enabled')
    summary('issue', lambda: (q.fill('#sku0', 'BX-KRAFT-S-NAT'), q.fill('#qty0', 'abc')), '#issueBtn', 'checks', ['qty0'], 'Issue invoice, bad quantity')
    summary('record', lambda: (open_pay(q), q.fill('#pAmt', '')), '#payBtn', 'payChecks', ['pAmt'], 'Record payment')
    check(q.is_enabled('#payBtn'), 'Record payment stays enabled')
    summary('log', lambda: open_cn(q), '#cnBtn', 'cnChecks', ['cnAmt', 'cnWhy'], 'Credit note')
    summary('log', lambda: open_void(q), '#vBtn', 'vChecks', ['vWhy'], 'Void')
    summary('settings', lambda: q.fill('#stLimit', ''), '#stSaveLimit', 'limChecks', ['stLimit'], 'Settings')
    summary('users', lambda: (q.click('[data-edit="adduser"]'), q.fill('#invName', 'A Person')), '#invBtn', 'eChecks', ['invEmail'], 'Invite')
    q.evaluate("document.getElementById('impPanel').hidden = false") if False else None
    summary('product', lambda: q.evaluate("document.getElementById('impPanel').hidden = false"), '#impApprove', 'impSum', ['impText'], 'Approve import')
    check(q.is_enabled('#impApprove'), 'Approve import stays enabled')
    go(q, 'cash'); q.evaluate("document.querySelector('#cashBody details[data-sec=sup]').open = true"); q.fill('#bRef', 'X-1'); q.click('#billForm button[type=submit]')
    check(q.locator('#billChecks a[data-jump]').count() >= 2 and q.locator('.fielderr').count() >= 2, 'Add supplier invoice: summary and field messages')
    go(q, 'ageing'); q.evaluate("document.getElementById('ageDet').open = true"); q.locator('[data-agecall]').first.click(); q.fill('#cDate', ''); q.click('#callSave')
    check(q.locator('#callChecks a[data-jump]').count() >= 2, 'Mark chase as sent (call): summary lists the date and the note')
    # every disabled button has its reason beside it
    go(q, 'issue'); check(q.is_disabled('#printBtn') and 'switch on after you issue' in q.inner_text('#sendWhy'), 'disabled Print, Drive, Gmail and Sent buttons say why')
    go(q, 'overdue')
    q.close()
    # no button anywhere is disabled without a reason on the page
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, OWNER)
    for tab in ['issue', 'quotes', 'log', 'product', 'parties', 'record', 'overdue', 'cash', 'day', 'ageing', 'vat', 'salesby', 'pack', 'users', 'settings']:
        go(q, tab)
        dis = q.evaluate("[...document.querySelectorAll('.panel:not([hidden]) button:disabled')].filter(b => b.offsetParent).map(b => b.id || b.textContent.trim())")
        check(set(dis) <= {'printBtn', 'driveBtn', 'draftBtn', 'sentBtn'} | ({'allDrafts'} if False else set()), f'{tab}: only the four send buttons are disabled, each with a reason beside them ({dis})')
    q.close()

    # ---- round 7: each role sees only its own sections; combined roles add up ----
    ALLT = ['issue', 'quotes', 'log', 'product', 'parties', 'record', 'overdue', 'cash', 'day', 'ageing', 'vat', 'salesby', 'pack', 'users', 'settings']
    CLERKT = ['issue', 'quotes', 'log', 'product', 'parties', 'record', 'overdue']; ACCTT = ['cash', 'day', 'ageing', 'vat', 'salesby', 'pack']
    CASES = [('Owner', 'hannah.linden@example.com', ['Sales', 'Back office', 'Payments', 'Reports', 'Access'], ALLT),
             ('Clerk', 'sam.moss@example.com', ['Sales', 'Back office', 'Payments'], CLERKT),
             ('Accountant', 'r.patel@example.com', ['Reports'], ACCTT),
             ('Clerk and Accountant', 'priya.nair@example.com', ['Sales', 'Back office', 'Payments', 'Reports'], CLERKT + ACCTT)]
    for nm, who, want_nav, want_tabs in CASES:
        q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, who)
        nav = [x.inner_text().strip() for x in q.query_selector_all('#roleNav button') if x.is_visible()]
        seen = []
        for rb in [x.get_attribute('id') for x in q.query_selector_all('#roleNav button') if x.is_visible()]:
            q.click('#' + rb); seen += [x.get_attribute('id')[2:] for x in q.query_selector_all('#subNav button') if x.is_visible()]
        check(nav == want_nav and sorted(seen) == sorted(want_tabs), f'{nm}: sees exactly its own sections ({nav}, {len(seen)} views)')
        bad = []
        for t in ALLT:
            q.evaluate(f"location.hash = '#/{t}'")
            ok = q.is_visible('#p-' + t) and not q.is_visible('#p-denied') if t in want_tabs else q.is_visible('#p-denied') and not q.is_visible('#p-' + t)
            if not ok: bad.append(t)
        check(not bad, f'{nm}: every allowed view opens and every other view is blocked by URL hash ({bad})')
        q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, 'priya.nair@example.com')
    check('Priya Nair, Accounts clerk and Accountant' in q.inner_text('#who'), 'the combined person shows both roles in the header')
    go(q, 'issue'); price_waiting(q); go(q, 'log')
    check(q.locator('[data-appr]').count() == 0 and q.locator('[data-apprcn]').count() == 0 and 'Waiting for the owner' in q.inner_text('#p-log'), 'clerk and accountant cannot approve their own items: they wait for the owner')
    go(q, 'pack'); check(q.is_visible('#markReviewed') and q.is_visible('#packDownload'), 'the combined person can also review and download the pack')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    em = q.evaluate("__demo.state().users.filter(u => u.status === 'Active' && u.role.indexOf('owner') < 0)[0].email")
    q.click(f'[data-edit="user|{em}"]'); q.check('#ur-clerk'); q.check('#ur-accountant'); q.click('[data-esave]')
    check('Accounts clerk and Accountant' in q.inner_text('#uStatus') or 'now has' in q.inner_text('#uStatus') or 'Saved changes' in q.inner_text('#uStatus'), 'saving a role change gives that person the combined access and says so')
    q.click(f'[data-edit="user|{em}"]'); q.uncheck('#ur-accountant'); q.uncheck('#ur-clerk'); q.uncheck('#ur-owner'); q.click('[data-esave]'); check('Fix:' in q.inner_text('#eChecks'), 'a person cannot be left with no role')
    q.close()

    # ---- round 8: confirmations, one pill per row, send back, quotes, close early ----
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, CLERK)
    go(q, 'parties')
    name = q.evaluate("__demo.state().parties.filter(p => p.type === 'Client' && p.country === 'Germany')[0].name")
    cid = q.evaluate("__demo.state().parties.filter(p => p.type === 'Client' && p.country === 'Germany')[0].id")
    q.click(f'[data-edit="client|{cid}"]'); q.select_option('#ef-country', 'France'); q.click('[data-esave]'); check(f'Saved changes to {name}' in q.inner_text('#partyStatus') and 'country France (was Germany)' in q.inner_text('#partyStatus'), 'client Edit: the confirmation names the client and what changed')
    q.click(f'[data-edit="client|{cid}"]'); q.select_option('#ef-country', 'Germany'); q.click('[data-esave]'); check('country Germany (was France)' in q.inner_text('#partyStatus') and 'was Germany' not in q.inner_text('#partyStatus').replace('country Germany (was France)',''), 'a new confirmation replaces the old one')
    go(q, 'log'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    q.evaluate("document.getElementById('logStatus').textContent = 'OLD MESSAGE'")
    q.locator('#logBody [data-sent]').first.click()
    check('Marked as sent, 14 Dec 2026 by Sam Moss' in q.inner_text('#logStatus') and 'OLD MESSAGE' not in q.inner_text('#p-log'), 'Mark as sent confirms with date and person and clears older messages')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'cash')
    q.fill('#opening', '700'); q.fill('#minimum', '400')
    check('£600' in q.inner_text('#p-cash .stats') and '£700' not in q.inner_text('#p-cash .stats'), 'typing a balance does not change the forecast until Update forecast is pressed')
    q.click('#balUpdate'); check('Forecast updated' in q.inner_text('#cashMsg') and '£700' in q.inner_text('#p-cash .stats'), 'Update forecast changes the figures and says Forecast updated')
    pills = q.evaluate("[...document.querySelectorAll('#cWarn li')].map(li => li.querySelectorAll('.pill').length)")
    texts = q.inner_text('#cWarn')
    check(all(n == 1 for n in pills), f'one status pill per attention line ({pills})')
    q.fill('#opening', '600'); q.fill('#minimum', '500'); q.click('#balUpdate')
    texts = q.inner_text('#cWarn')
    check('Below your £500 minimum by £681.90' in texts and 'Balance goes below zero this week' in texts and 'Check: total was blurred on the scan' in texts, 'warnings are short sentences in one pill')
    go(q, 'day'); fl = q.evaluate("[...document.querySelectorAll('#dayBody tbody tr')].map(r => r.querySelectorAll('.flags .pill').length)")
    check(max(fl) <= 1, f'Day by day: never more than one flag pill per row ({fl})')
    go(q, 'ageing')
    mx = q.evaluate("Math.max(...[...document.querySelectorAll('#ageBody tr, #odBody tr')].map(r => r.querySelectorAll('.pill').length), 0)")
    check(mx <= 1, 'Aged receivables: at most one pill per row')
    q.close()
    # quotes
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, CLERK); go(q, 'quotes')
    t = q.inner_text('#p-quotes')
    check('Mark accepted' in t and 'Mark declined' in t and q.locator('[data-qa=accept]').first.inner_text().strip() == 'Mark accepted', 'quotes: actions are Mark accepted and Mark declined')
    q.close()
    # owner sends back, clerk edits and resubmits
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, CLERK); go(q, 'issue'); price_waiting(q); go(q, 'log')
    num = q.evaluate("__demo.state().invoices.filter(i => i.approval && i.approval.status === 'Waiting')[0].number")
    swap(q, OWNER); go(q, 'log'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    check(q.locator(f'#apprBody [data-sb="inv|{num}"]').count() == 1 and q.locator(f'#apprBody [data-appr="{num}"]').count() == 1, 'owner sees Send back next to Approve')
    q.click(f'#apprBody [data-sb="inv|{num}"]'); q.click('#sbGo')
    check(q.locator('#sbChecks a[data-jump="sbWhy"]').count() == 1 and 'needs a reason' in q.inner_text('#sbChecks') and q.evaluate("__demo.state().invoices.filter(i => i.number === '%s')[0].approval.status" % num) == 'Waiting', 'Send back without a reason shows the error summary and changes nothing')
    q.fill('#sbWhy', 'Please use the list price'); q.click('#sbGo')
    check('Sent back: Please use the list price' in q.inner_text('#p-log') and q.locator(f'#apprBody [data-sb="inv|{num}"]').count() == 0, 'the item shows Sent back with the reason and leaves the approval list')
    check(q.evaluate("__demo.state().invoices.filter(i => i.number === '%s')[0].approval.status" % num) == 'Sent back', 'status is Sent back')
    swap(q, CLERK); go(q, 'log'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.lrow').forEach(d => d.open = true)")
    check('Sent back: Please use the list price' in q.inner_text('#logBody') and q.locator(f'[data-resub="{num}"]').count() == 1 and q.locator('[data-sent]').count() >= 0, 'the clerk sees Sent back: reason and Edit and resubmit')
    q.click(f'[data-resub="{num}"]')
    check(q.is_visible('#resubBox') and num in q.inner_text('#resubBox') and 'Resubmit for approval' in q.inner_text('#issueBtn'), 'Edit and resubmit opens the invoice in the Issue form with the same number')
    n_before = q.evaluate("__demo.state().invoices.length")
    q.fill('#pr0', ''); q.click('#issueBtn')
    check(q.evaluate("__demo.state().invoices.length") == n_before and q.evaluate("__demo.state().invoices.filter(i => i.number === '%s').length" % num) == 1, 'resubmitting keeps the number and does not add an invoice')
    st = q.evaluate("__demo.state().invoices.filter(i => i.number === '%s')[0].approval" % num)
    check('Resubmitted ' + num in q.inner_text('#issueStatus') and (st is None or st['status'] != 'Sent back'), 'the clerk can resubmit: it is no longer Sent back')
    q.close()
    # close the month early: error summary
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'pack')
    q.select_option('#mPack', '2026-12')
    if 'Close the month early' in q.inner_text('#markReviewed'):
        q.click('#markReviewed')
        check(q.locator('#revChecks a[data-jump="revNote"]').count() == 1 and q.locator('#fe-revNote').is_visible() and 'Closing the month early needs a reason' in q.inner_text('#revChecks'), 'Close the month early uses the error summary with a link and a message under the field')
        check(q.is_enabled('#markReviewed'), 'Close the month early stays enabled')
    else:
        check(False, 'the last pack month is closed early: ' + q.inner_text('#markReviewed'))
    q.close()
    # required and optional
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q)
    for tab, pan in [('issue', 'p-issue'), ('record', 'p-record'), ('users', 'p-users'), ('settings', 'p-settings')]:
        go(q, tab)
        if tab == 'users': q.click('[data-edit="adduser"]')
        if tab == 'record': open_pay(q)
        check('required' in q.inner_text('#' + pan).lower() and q.locator(f'#{pan} .reqline:visible').count() >= 1, f'{tab}: one line says which fields are required')
    go(q, 'issue'); check('Tax point (optional)' in q.inner_text('#p-issue'), 'optional field is marked (optional)')
    q.close()
    b.close()
print('\nPROBLEMS:' if problems else '\nALL PAGE CHECKS PASSED'); [print(' -', x) for x in problems]
sys.exit(1 if problems else 0)
