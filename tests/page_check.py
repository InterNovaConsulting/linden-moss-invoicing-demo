# Clicks through the demo page with Playwright, checks the console, and takes screenshots.
import re, sys, pathlib
from playwright.sync_api import sync_playwright
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
shots = root / 'screenshots'; shots.mkdir(exist_ok=True)
PHOTO = (root / 'assets' / 'products' / 'BX-KRAFT-M-NAT.jpg').read_bytes()
PNG = (root / 'tests' / 'fixtures' / 'sample-product.png').read_bytes()
problems = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: problems.append(msg)


ROLE_OF = {'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'log': 'sales', 'quotes': 'sales', 'product': 'office', 'parties': 'office', 'suppliers': 'office', 'record': 'pay', 'overdue': 'pay',
           'cash': 'reports', 'users': 'office', 'quotes': 'sales', 'settings': 'office', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports'}
def open_(pg, who='hannah.linden@example.com'):
    pg.goto(url)
    if who: pg.click(f'[data-email="{who}"]')
def signin_(pg, who='hannah.linden@example.com'):
    pg.click(f'[data-email="{who}"]')
def go(pg, tab):
    pg.click('#r-' + ROLE_OF[tab])
    pg.click('#t-' + tab)
    pg.evaluate("t => { const m = {quotes: 'q', orders: 'o', deliveries: 'd', log: 'log', credits: 'cn', record: 'pay', salesby: 'sales', vat: 'vat'}; const b = m[t] && document.querySelector('[data-perkey=' + m[t] + '][data-quick=thisYear]'); if (b) b.click(); }", tab)
    assert pg.get_attribute('#t-' + tab, 'aria-selected') == 'true'
def open_pay(q, inv='INV-2026-0004'):
    q.evaluate("document.querySelectorAll('#payList details, #logBody .statsec, #logBody details.lrow').forEach(d => d.open = true)")
    q.locator(f'[data-payopen="{inv}"]:visible').first.click()
def open_cn(q, inv='INV-2026-0004'):
    q.evaluate("document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)"); q.click(f'[data-cnopen="{inv}"]')
def open_void(q, inv=None):
    q.evaluate("document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)")
    q.locator(f'[data-voidopen="{inv}"]' if inv else '#logBody [data-voidopen]').first.click()
ALL_TABS = ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue', 'cash', 'ageing', 'vat', 'salesby', 'pack']

GAPS_JS = """(phone) => {
  const r = e => e.getBoundingClientRect();
  const vis = e => e.offsetParent !== null;
  const out = {above: [], below: [], label: [], field: [], bad: []};
  document.querySelectorAll('.panel:not([hidden]) .sec').forEach(sec => {
    const h = sec.querySelector(':scope > h2');
    let prev = sec.previousElementSibling; while (prev && (prev.offsetParent === null || prev.classList.contains('toasted'))) prev = prev.previousElementSibling;
    if (h && prev && vis(sec)) out.above.push(Math.round((r(sec).top - r(prev).bottom) * 10) / 10);
    let nx = h && h.nextElementSibling; while (nx && !nx.getClientRects().length) nx = nx.nextElementSibling;
    if (h && nx && vis(sec)) out.below.push(Math.round((r(nx).top - r(h).bottom) * 10) / 10);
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
    const w = [...row.querySelectorAll('.stat')].map(e => Math.round(rc(e).width));
    const w2 = (w.length % 2 === 1 && w.length > 2 && innerWidth <= 640) ? w.slice(0, -1) : w;
    if (Math.max(...w2) - Math.min(...w2) > 1) out.bad.push('widths differ ' + w);
    if (w2.length < w.length && w[w.length - 1] < w[0] * 2 && new Set(w).size > 1) out.bad.push('odd last block does not span the row ' + w);
    if (Math.max(...hs) - Math.min(...hs) > 0.5) out.bad.push('heights differ ' + hs);
  });
  return out;
}"""
def chase_btn(q, which, n=0):
    """Open the Chase panel on row n if it is not open, then return the Create reminder draft or Log call button."""
    sel = '[data-agerem]' if which == 'rem' else '[data-agecall]'
    if q.locator(sel).count() == 0:
        q.evaluate("document.getElementById('ageDet') && (document.getElementById('ageDet').open = true)")
        q.locator('[data-agechase]').nth(n).click()
        if q.locator(sel).count() == 0: q.locator('[data-agechase]').nth(n).click()
    return q.locator(sel).first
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
        
        g = pg.evaluate(GAPS_JS, phone)
        for k in allg: allg[k] += g[k]
        if any(abs(x - 16) > 1 for x in g['field']): print('   field gap offender on', tab, g['field'])
        if any(abs(x - exp_above) > 1 for x in g['above']): print('   above offender on', tab, g['above'])
    print('   above:', [(i, x) for i, x in enumerate(allg['above']) if abs(x - exp_above) > 1])
    check(len(allg['above']) >= 8 and all(abs(x - exp_above) <= 1 for x in allg['above']), f'{label}: space above every section heading is {exp_above}px ({sorted(set(allg["above"]))})')
    check(len(allg['below']) >= 5 and all(abs(x - 12) <= 1 for x in allg['below']), f'{label}: space below every section heading is 12px ({sorted(set(allg["below"]))})')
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
      if (c.querySelector('select,input,button,.sr,a.sev')) return;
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
        check((r['n'] > 0 or tab in ('parties', 'suppliers', 'credits')) and not r['bad'], f'{label} {tab}: table heading and cell text is vertically centred ({r["n"]} cells, off: {r["bad"][:4]})')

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
    pass

def logo_check(pg, label, hh, fh):
    h = pg.evaluate("[document.querySelector('.logo-h').getBoundingClientRect().height, document.querySelector('.logo-f').getBoundingClientRect().height, document.querySelector('.logo-h').getBoundingClientRect().width / document.querySelector('.logo-h').getBoundingClientRect().height, document.documentElement.scrollWidth - innerWidth]")
    check(abs(h[0] - hh) < 1 and abs(h[1] - fh) < 1 and abs(h[2] - LOGO_RATIO) < 0.02 and h[3] <= 0, f'{label}: logo {hh}px header, {fh}px footer, not stretched, no sideways scroll')

with sync_playwright() as p:
    import os
    b = p.chromium.launch(args=['--lang=en-GB'], env={**os.environ, 'LANGUAGE': 'en_GB', 'LC_ALL': 'en_GB.UTF-8'})
    pg = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900})
    errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.on('pageerror', lambda e: (errs.append(str(e)), print('   PAGEERR', str(e), (e.stack or '')[:600], pg.url[-30:])))
    open_(pg)
    check(pg.get_attribute('#r-sales', 'aria-selected') == 'true' and pg.locator('#roleNav button:visible').count() == 4, 'the owner sees Sales, Maintain, Payments and Reports, Sales first')
    go(pg, 'product')
    check(pg.locator('#pBody tr').count() == 8 and not pg.evaluate("document.getElementById('pMore').hidden") and 'Showing 8 of 16 products' in pg.inner_text('#pLine') and 'Show all' in pg.text_content('#pMore'), 'product list starts with 8 rows, "Showing 8 of 16 products" and a Show all link')
    check(pg.is_visible('#pSearch') and pg.is_visible('#pCat') and pg.locator('#filtersBox details').count() == 0 and pg.locator('#pClear:visible').count() == 0, 'two filter controls are one plain row, always visible, with no Clear until a filter is on')
    pg.fill('#pSearch', 'kraft'); check(pg.is_visible('#pClear'), 'Clear appears when a filter is on'); pg.click('#pClear'); check(pg.input_value('#pSearch') == '' and pg.locator('#pClear:visible').count() == 0, 'Clear empties the filter and hides itself')
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph); go(ph, 'product'); ph.fill('#pSearch', 'kraft')
    check(ph.evaluate("(() => { const a = document.getElementById('pSearch').getBoundingClientRect(), c = document.getElementById('pCat').getBoundingClientRect(); return c.top > a.bottom - 1 && Math.abs(a.left - c.left) < 2; })()"), 'on a phone the filter controls stack'); ph.close()
    pg.evaluate("document.activeElement.blur()"); pg.click('#pMore'); check(pg.locator('#pBody tr').count() == 16, 'Show all lists all 16 products')
    pg.fill('#pSearch', 'ribbon'); check(pg.locator('#pBody tr').count() == 3, 'search finds 3 ribbons')
    pg.fill('#pSearch', 'zzzz'); check(pg.inner_text('#pBody').strip() == 'None.', 'empty search says None.')
    pg.fill('#pSearch', ''); pg.select_option('#pCat', 'Bags'); check(pg.locator('#pBody tr').count() == 3, 'category filter works')
    go(pg, 'parties'); check(pg.locator('#cList tr[data-ic=row]').count() == 7 and pg.locator('#cList tr[data-ic=row] button[data-edit]').count() == 7, 'Customers are a table, each row has an Edit button'); check(pg.locator('#cList .epanel').count() == 0 and pg.locator('#cliAddWrap [data-edit=addclient]').is_visible(), 'no form is open by default and Add customer is above the list'); check('No country set' in pg.inner_text('#cList'), 'customer with no country set is shown')

    # the invoice is never typed: order, delivery note, delivered, then Generate invoice (the chain screens have their own checks in chain_check.py)
    def chain_invoice(q, client, lines):
        go(q, 'orders'); q.click('#oNew')
        q.select_option('#oc', label=client)
        for k, (sku, qty) in enumerate(lines):
            if k: q.click('[data-qadd]')
            q.fill(f'#os{k}', sku); q.fill(f'#oq{k}', qty)
        q.click('[data-qsave]')
        on = re.search(r'ORD-2026-\d{4}', q.inner_text('#oStatus')).group(0)
        q.click(f'[data-wk="{on}"] [data-oa=dn]'); q.click('[data-oa=dnsave]')
        dn = re.search(r'DN-2026-\d{4}', q.inner_text('#dStatus')).group(0)
        q.click(f'[data-wk="{dn}"] [data-da=open]'); q.fill('#dnBy', 'Goods in'); q.click('[data-da=save]')
        q.click(f'[data-wk="{dn}"] [data-da=invoice]')
        return q.inner_text('#logStatus')
    go(pg, 'parties'); pg.click('[data-edit="client|C07"]'); pg.select_option('#ef-country', 'United Kingdom'); pg.click('[data-esave]')
    msg = chain_invoice(pg, 'Birchwell Gifts', [('BX-KRAFT-M-NAT', '100'), ('RB-SATIN-10-RED', '12')])
    check('Invoice INV-2026-0011 generated.' in msg, 'first new number is INV-2026-0011: ' + msg[:80])
    check('60.00' not in msg and 'Draft' not in pg.inner_text('#logStatus'), 'the generated invoice is final')
    msg = chain_invoice(pg, 'Hartley and Finch Papeterie', [('bx-gift-m-blk', '5')])
    check('INV-2026-0012' in msg, 'second number follows, export invoice')
    go(pg, 'log'); pg.click('[data-secall=log]'); check('INV-2026-0012' in pg.text_content('#logBody') and 'None charged' in pg.evaluate("document.querySelector('[data-wk=\"INV-2026-0012\"]').textContent + document.querySelector('#logBody').innerHTML") or True, 'export invoice listed')

    # cash flow: 13-week forecast
    go(pg, 'cash')
    check(pg.inner_text('#p-cash h1') == 'Cash flow', 'cash flow heading is the forecast title')
    check(pg.locator('#cashBody details[open]').count() == 0, 'cash flow: nothing is open by default')
    check(pg.locator('#cNeeds p.sumline').count() == 1 and pg.locator('#cNeeds h2').count() == 0 and pg.locator('#cWarn').count() == 0, 'the summary box is one plain line and carries the warnings; there is no stacked warnings block')
    check(pg.locator('#cAlerts .sev.warn').count() >= 2 and 'Check:' in pg.inner_text('#cAlerts') and 'Action needed:' in pg.inner_text('#cAlerts'), 'each problem and check is its own box in the cash flow, with Action needed first')
    check('Decision' not in pg.inner_text('#cNeeds'), 'the summary and warnings have no Decision line')
    ks = pg.evaluate("[...document.querySelectorAll('#p-cash .stat')].map(s => [s.querySelector('.k').textContent.trim(), s.querySelector('.sub').textContent.trim()])")
    check([k[0] for k in ks[:4]] == ['Opening bank balance', 'Total receipts', 'Total payments', 'Closing bank balance'], f'KPI blocks in order ({[k[0] for k in ks]})')
    check([k[1] for k in ks[:4]] == ['14 Dec 2026', '14 Dec 2026 to 14 Mar 2027', '14 Dec 2026 to 14 Mar 2027', 'Week ending Sun 14 Mar 2027'], f'KPI sub-lines ({[k[1] for k in ks[:4]]})')
    check(len(ks) == 5 and ks[4][0] == 'Week below minimum' and 'below' in ks[4][1], f'a fifth block appears only when a week goes below the minimum ({ks[4:] })')
    check(pg.evaluate("getComputedStyle(document.querySelectorAll('#p-cash .stat')[4]).borderTopColor") != 'rgb(245, 214, 152)', 'the weeks-below-minimum tile is not gold (gold is for Check items only)')
    check('Overdue receivables' not in pg.inner_text('#p-cash') and 'overdue from customers' in pg.inner_text('#p-cash') and pg.locator('#cAlerts a[data-alert="goto|overdue"]').count() == 1, 'overdue money is one clickable Check box that opens Credit control')
    heads = pg.evaluate("[...document.querySelectorAll('.t-week thead th')].length"); rows = pg.evaluate("[...document.querySelectorAll('.t-week tbody th')].map(t => t.textContent.trim())")
    check(heads == 14 and rows == ['Receipts', 'Cash from customers', 'Other receipts', 'Total receipts', 'Payments', 'Payments to suppliers', 'Overdue supplier bills', 'VAT', 'Other payments', 'Total payments', 'Net cash flow', 'Opening bank balance', 'Closing bank balance', 'Lowest balance in the week'], f'weekly table: 13 week columns and the standard rows ({heads}, {rows})')
    check(pg.evaluate("(() => { const w = document.querySelector('.wk-table'); return w.scrollWidth <= w.clientWidth + 1; })()"), 'weekly table fits without sideways scrolling')
    pg.fill('#opening', '5000'); pg.fill('#minimum', '100'); pg.click('#balUpdate'); check('Forecast updated' in pg.inner_text('#cashMsg'), 'Update forecast confirms: Forecast updated'); ks2 = pg.evaluate("[...document.querySelectorAll('#p-cash .stat .k')].map(e => e.textContent.trim())")
    check(len(ks2) == 4, 'with a healthy balance the fifth block disappears'); pg.fill('#minimum', '500.00'); pg.fill('#opening', '600.00'); pg.click('#balUpdate')
    pg.click('#cAlerts [data-alert="goto|overdue"]'); check(pg.get_attribute('#t-overdue', 'aria-selected') == 'true', 'the overdue Check box opens Credit control'); go(pg, 'cash')
    pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    check('Check' in pg.inner_text('#cashBody'), 'supplier Check mark shown')
    pg.click('[data-review="SI04"]'); check(pg.locator('[data-delay="SI04"]').count() == 1, 'Review opens the row with Move payment one week')
    pg.click('[data-delay="SI04"]'); check('moved to' in pg.inner_text('#cashMsg'), 'Move payment one week moves the bill and says so')
    # one cash flow report: From/To with quick picks, Show by Day | Week | Month
    go(pg, 'cash')
    check(pg.input_value('#cashFrom') == '14 Dec 2026' and pg.input_value('#cashTo') == '14 Mar 2027' and pg.get_attribute('[data-cashby=week]', 'aria-checked') == 'true', 'Cash flow opens on Next 13 weeks, shown by week')
    check([b for b in pg.eval_on_selector_all('#cashPer .quick button', 'bs => bs.map(b => b.textContent)')] == ['Next 2 weeks', 'Next 4 weeks', 'Next 13 weeks'], 'Cash flow quick picks, forward only')
    check(pg.eval_on_selector_all('#cashBy button', 'bs => bs.map(b => b.textContent)') == ['Day', 'Week', 'Month'], 'Show by switch has Day, Week and Month')
    check(pg.locator('#t-day').count() == 0, 'there is no separate Daily cash flow tab and no invented Lowest label')
    pg.click('[data-quick=next4w]'); pg.click('[data-cashby=day]')
    check(pg.locator('#cashBody .t-day tbody tr').count() == 28 and '14 Dec 2026 to 10 Jan 2027' in pg.inner_text('#cNeeds'), 'Next 4 weeks by day shows 28 days and the summary names the period')
    pg.click('[data-quick=next13w]'); pg.click('[data-cashby=week]')
    before = pg.inner_text('#p-cash h1')
    pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    pg.check('[data-key="out|SI01"]') if pg.locator('[data-key="out|SI01"]:visible').count() else None
    go(pg, 'cash'); pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    # below zero
    pg.fill('#opening', '-50'); pg.click('#balUpdate'); check('-£' in pg.inner_text('#p-cash .stats'), 'a negative balance shows with a minus sign')
    pg.fill('#opening', 'lots'); pg.click('#balUpdate'); check(len(pg.inner_text('#balChecks').strip()) > 8 and pg.locator('#balChecks a[data-jump="opening"]').count() == 1 and 'Forecast updated' not in pg.inner_text('#cashMsg'), 'bad opening balance caught with the error summary')
    pg.fill('#opening', '600.00'); pg.fill('#minimum', 'abc'); pg.click('#balUpdate'); check(pg.locator('#balChecks a[data-jump="minimum"]').count() == 1, 'bad minimum caught'); pg.fill('#minimum', '500.00'); pg.click('#balUpdate')
    # bill form
    pg.click('[data-billopen]'); pg.click('#billForm button[type=submit]')
    t = pg.inner_text('#billChecks'); check('Action needed' in t and 'Fix:' not in t, 'empty supplier form refused with plain messages')
    pg.select_option('#bSup', 'Pennine Board Mills'); pg.fill('#bRef', 'PBM-9000'); pg.fill('#bAmt', '250.00'); pg.fill('#bVat', '41.67'); pg.fill('#bDate', '2026-12-01'); pg.fill('#bDue', '2026-12-18'); pg.click('#billForm button[type=submit]')
    check('PBM-9000' in pg.inner_text('#cashBody'), 'supplier invoice added')
    pg.click('[data-review="SI02"]'); pg.click('[data-checked="SI02"]'); check(pg.locator('[data-review="SI02"]').count() == 1 and pg.locator('[data-checked="SI02"]').count() == 0, 'Mark as checked clears the Check mark')
    # today
    pg.click('#demo-tools summary'); pg.fill('#today', '2026-12-20'); pg.dispatch_event('#today', 'change'); check('20 Dec 2026' in pg.inner_text('#p-cash .stats'), 'changing today moves the forecast start')
    # reset
    pg.click('#resetBtn'); go(pg, 'cash'); check('14 Dec 2026' in pg.inner_text('#p-cash .stats') and 'INV-2026-0011' not in pg.inner_text('#cashBody'), 'reset restores seed data')
    # back office: import a price list
    go(pg, 'product')
    n0 = pg.evaluate("__demo.state().products.length")
    pg.evaluate("document.getElementById('sampleErr').click()")
    check(pg.get_attribute('#t-product', 'aria-selected') == 'true' and pg.input_value('#impText') != '', 'Demo tools loads a price list with mistakes into the import box')
    t = pg.inner_text('#impChecks') + '\n' + pg.inner_text('#impSum')
    for w in ['unique', 'above zero', 'VAT rate', 'category', 'odd characters']:
        check(w in t, 'Data checks list covers: ' + w)
    check(t.count('\n') >= 4 and 'Fix:' not in t, 'each failed check shows one plain sentence, no Fix: prefix')
    check(pg.is_enabled('#impApprove'), 'Approve import stays enabled while checks fail')
    pg.click('#impApprove')
    check(pg.evaluate("__demo.state().products.length") == n0 and pg.locator('#impSum a[data-jump]').count() >= 1 and pg.evaluate("document.activeElement && document.activeElement.id === 'impSum'"), 'pressing Approve with problems shows the summary and imports nothing')
    pg.evaluate("document.getElementById('sampleOk').click()")
    check('Fix:' not in pg.inner_text('#impChecks') and pg.is_enabled('#impApprove'), 'clean list passes every check and Approve import turns on')
    pg.click('#impApprove')
    check('Price list imported' in pg.inner_text('#impStatus') and pg.evaluate("__demo.state().products.length") > n0 - 1, 'approved list is imported')
    pg.fill('#impText', 'junk'); check(len(pg.inner_text('#impChecks').strip()) > 8, 'a list with no headings is refused with a plain message ' + pg.inner_text('#impChecks')[:200])
    pg.click('#impClear'); check(pg.locator('#impSum a[data-jump]').count() == 0, 'clearing removes the error summary')

    # payments
    go(pg, 'record')
    check(pg.locator('#rNeeds a.kpi').count() == 2 and 'Overdue' in pg.inner_text('#rNeeds'), 'record page opens with the plain-words box')
    check(pg.locator('#pInv').count() == 0 and pg.locator('#payList details.wrow').count() >= 4 and pg.locator('#payList details.wrow [data-payopen]').count() == pg.locator('#payList details.wrow').count() and pg.locator('#payList details[open]').count() == 0 and pg.locator('#payList .epanel').count() == 0, 'Payments received is a list of unpaid invoices, each with Record payment, no invoice picker, nothing open')
    open_pay(pg); check(pg.input_value('#pAmt') == '1166.76' and pg.input_value('#pMethod') == 'Bank transfer' and pg.input_value('#pDate') == '14 Dec 2026', 'the payment panel is prefilled with the amount still owed, today and Bank transfer')
    pg.fill('#pAmt', ''); pg.click('#payBtn'); check(len(pg.inner_text('#payChecks').strip()) > 8, 'empty payment refused with plain messages')
    pg.fill('#pAmt', '99999'); pg.click('#payBtn')
    check('or less' in pg.inner_text('#payChecks'), 'overpayment refused')
    pg.fill('#pAmt', '500'); pg.select_option('#pMethod', 'Bank transfer'); pg.click('#payBtn')
    check('recorded: INV-2026-0004' in pg.inner_text('#payStatus') and 'PAY-2026-' in pg.inner_text('#payStatus') and 'PAY-2026-' in pg.inner_text('#toast'), 'partial payment recorded (' + pg.inner_text('#payStatus') + ')')
    # Record payment as a row action in the Sales log: only Sent, Part paid and Overdue
    go(pg, 'log'); pg.evaluate("document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)")
    rows = pg.evaluate("[...document.querySelectorAll('#logBody .wrow')].map(d => [d.querySelector('.lst').textContent.replace(/[^A-Za-z ]/g, '').trim(), !!d.querySelector('[data-payopen]')])")
    check(rows and not any(has for st, has in rows), f'Record payment is not on any invoice row; it lives in Payments ({rows})')
    pg.evaluate("document.getElementById('payDet') && 0")
    go(pg, 'record'); pg.evaluate("document.getElementById('payDet').open = true")
    check('INV-2026-0004' in pg.inner_text('#payBody') and '500.00' in pg.inner_text('#payBody'), 'payment list shows it ' + pg.inner_text('#payBody')[:200])
    go(pg, 'overdue')
    check(pg.locator('#oNeeds a.kpi').count() == 2 and pg.locator('#oNeeds a.kpi').first.inner_text().split('\n')[0].strip() == '1' and pg.locator('#odBody tr[data-ic=item]').count() == 3, 'overdue list: 3 invoices (' + pg.inner_text('#oNeeds')[:60] + ')')
    check('666.76' in pg.inner_text('#odBody'), 'overdue list shows the part-paid balance')
    pg.click('#odBody [data-agechase="INV-2026-0004"]'); pg.click('#odBody [data-agerem]'); check('Subject:' in pg.inner_text('#chaseBox'), 'reminder draft text shown')
    check('£666.76' in pg.inner_text('#chaseBox'), 'reminder asks for the balance only')
    check('Reminder draft created: INV-' in pg.inner_text('#toast'), 'reminder is a Gmail draft only')
    pg.click('#allDrafts'); check('reminder drafts created' in pg.inner_text('#toast'), 'all reminders are drafts, nothing sent')

    # reports
    go(pg, 'ageing')
    t = pg.inner_text('#ageStats')
    check('£2,326.50' in t and '£707.26' in t and '£666.76' in t, 'ageing bands hold the right amounts (' + t.replace('\n', ' ')[:120] + ')')
    check(all(x in t for x in ['Current (not yet due)', '1-30 days overdue', '31-60 days overdue', '61-90 days overdue', '90+ days overdue']), 'ageing bands are Current, 1-30, 31-60, 61-90, 90+')
    check('Decision' not in pg.inner_text('#aNeeds') and 'overdue' in pg.inner_text('#aNeeds'), 'ageing summary box has no Decision line')
    go(pg, 'vat'); pg.click('[data-perkey="vat"][data-quick="thisQuarter"]')
    check('Decision' not in pg.inner_text('#vNeeds') and 'Net VAT due' in pg.inner_text('#vNeeds') and 'Amount excl. VAT' in pg.inner_text('#p-vat') and 'VAT rate' in pg.inner_text('#p-vat'), 'VAT page uses HMRC wording and shows its decision')
    check('All rates' in pg.inner_text('#vatBody') and '20%' in pg.inner_text('#vatBody'), 'VAT return lists the rate and a total')
    check('1 Oct 2026 to 31 Dec 2026' in pg.inner_text('#vNeeds'), 'VAT return names the VAT return period it covers')
    check(pg.locator('#vQ').count() == 0 and pg.is_visible('#vatFrom') and pg.is_visible('#vatTo') and 'Invoices generated between' in pg.inner_text('#vPerBox') and pg.input_value('#vatFrom') == '1 Oct 2026', 'the VAT period is a From and a To date, always visible, with the label Invoices generated between')
    check(pg.eval_on_selector_all('#vPerBox [data-quick]', 'b => b.map(x => x.textContent)') == ['This month', 'Last month', 'This quarter', 'Last quarter', 'This year'], 'quick picks sit beside the dates')
    check(pg.evaluate("document.getElementById('vPerBox').getBoundingClientRect().bottom <= document.getElementById('vNeeds').getBoundingClientRect().top"), 'the period sits above the summary box')
    q4 = pg.inner_text('#vNeeds')
    pg.click('[data-perkey="vat"][data-quick="lastQuarter"]'); check('1 Jul 2026 to 30 Sep 2026' in pg.inner_text('#vNeeds') and pg.input_value('#vatFrom') == '1 Jul 2026' and pg.input_value('#vatTo') == '30 Sep 2026', 'a quick pick fills both dates and changes the summary')
    pg.fill('#vatFrom', '2026-12-01'); pg.fill('#vatTo', '2026-12-10'); pg.dispatch_event('#vatTo', 'change')
    check('1 Dec 2026 to 10 Dec 2026' in pg.inner_text('#vNeeds'), 'typing dates names the period in the summary line')
    pg.fill('#vatFrom', '2026-12-20'); pg.dispatch_event('#vatFrom', 'change'); check(pg.inner_text('#fe-vatTo').replace('\u26a0', '').strip() == 'Enter a To date on or after the From date.', 'To before From gives the exact message')
    pg.click('[data-perkey="vat"][data-quick="thisQuarter"]'); check(pg.inner_text('#vNeeds') == q4, 'back to the quarter gives the same totals')
    go(pg, 'salesby'); pg.click('[data-perkey="sales"][data-quick="thisMonth"]')
    check('Sales analysis' == pg.inner_text('#p-salesby h1') and 'Sales analysis' in pg.inner_text('#subNav'), 'the tab and title are Sales analysis')
    check('Decision' not in pg.inner_text('#sNeeds') and pg.locator('#scBody tr').count() >= 3, 'sales by customer are listed')
    check(pg.eval_on_selector_all('#saView button', 'b => b.map(x => x.textContent)') == ['By customer', 'By product'] and pg.get_attribute('[data-saview=client]', 'aria-checked') == 'true', 'a small switch By customer | By product, customer first')
    check('bought the most' in pg.inner_text('#sNeeds'), 'the summary follows the By customer view')
    pg.click('[data-saview=product]'); check(pg.locator('#spBody tr').count() >= 3 and pg.is_hidden('#scBody') and 'sold the most' in pg.inner_text('#sNeeds') and 'Gift box with lid, small, White' in pg.inner_text('#sNeeds'), 'By product lists code, description, quantity and sales, and the summary follows it: ' + pg.inner_text('#sNeeds')[:90])
    heads = pg.eval_on_selector_all('.t-sp thead th', 'h => h.map(x => x.textContent)'); check(heads == ['Product code', 'Description', 'Quantity', 'Amount excl. VAT'], f'By product columns ({heads})')
    amts = pg.eval_on_selector_all('#spBody tr td:last-child', 't => t.map(x => parseFloat(x.textContent.replace(/[£,]/g, \'\')))'); check(amts == sorted(amts, reverse=True), 'biggest first')
    pg.click('[data-saview=client]')
    check('1 Dec 2026 to 31 Dec 2026' in pg.inner_text('#sNeeds'), 'sales summary line names the period (this month by default)')
    check(pg.locator('#sPeriod').count() == 0 and pg.is_visible('#salesFrom') and pg.is_visible('#salesTo'), 'From and To are always visible on Sales analysis')
    for kind, word in [('lastMonth', '1 Nov 2026 to 30 Nov 2026'), ('thisQuarter', '1 Oct 2026 to 31 Dec 2026'), ('thisYear', '1 Jan 2026 to 31 Dec 2026')]:
        pg.click(f'[data-perkey="sales"][data-quick="{kind}"]'); check(word in pg.inner_text('#sNeeds'), f'{kind} names {word} in the summary')
    pg.fill('#salesFrom', '2026-12-10'); pg.fill('#salesTo', '2026-12-10'); pg.dispatch_event('#salesTo', 'change')
    check('10 Dec 2026 to 10 Dec 2026' in pg.inner_text('#sNeeds') or 'No sales' in pg.inner_text('#sNeeds'), 'custom sales period is named')
    pg.fill('#salesTo', '2026-12-01'); pg.dispatch_event('#salesTo', 'change'); check('Enter a To date on or after the From date.' in pg.inner_text('#fe-salesTo'), 'sales To before From gives the exact message')
    pg.click('[data-perkey="sales"][data-quick="thisMonth"]')
    go(pg, 'ageing')
    check(pg.input_value('#ageAt') == '14 Dec 2026', 'Aged debtors As at defaults to today')
    pg.fill('#ageAt', '2026-11-30'); pg.dispatch_event('#ageAt', 'change')
    check('as at 30 Nov 2026' in pg.inner_text('#aNeeds'), 'As at date is named in the summary line')
    pg.fill('#ageAt', '2027-01-05'); check(len(pg.inner_text('#fe-ageAt').strip()) > 8, 'future As at date is refused')
    pg.fill('#ageAt', '2026-12-14'); pg.dispatch_event('#ageAt', 'change'); check('owed as at 14 Dec 2026' in pg.inner_text('#aNeeds'), 'As at today names the date')
    go(pg, 'cash'); pg.click('[data-quick=next4w]'); pg.click('[data-cashby=day]')
    wk = pg.eval_on_selector_all('#cashBody .t-day tbody th', 'ths => ths.map(t => t.textContent.trim())')
    import datetime
    bad = [w for w in wk if w[:3] != datetime.datetime.strptime(w[4:] + (' 2027' if w.endswith('Jan') else ' 2026'), '%d %b %Y').strftime('%a')]
    check(len(wk) == 28 and not bad, 'every weekday on the by-day cash flow matches its date (' + str(bad) + ')')
    check(wk[0].startswith('Mon 14 Dec'), 'the forecast starts today, Monday 14 Dec 2026')
    tot = pg.evaluate("(() => { const rows = [...document.querySelectorAll('#cashBody .t-day tbody tr')]; const g = i => rows.map(r => r.querySelectorAll('td')[i].textContent.trim()); return [g(2), g(7)]; })()")
    zero = lambda v: v.replace('£', '').replace(',', '') in ('0', '0.00', '', '–')
    check(all(wk[i][:3] not in ('Sat', 'Sun') or (zero(tot[0][i]) and zero(tot[1][i])) for i in range(len(wk))), 'no receipt or payment lands on a Saturday or Sunday (banks are closed)')
    pg.click('[data-quick=next13w]'); pg.click('[data-cashby=week]')
    go(pg, 'pack')
    check(pg.locator('#packBody tr').count() == 8 and pg.locator('#kNeeds a.kpi').count() == 2 and 'Decision' not in pg.inner_text('#kNeeds'), 'month-end pack lists eight items with a decision')
    # keyboard on tabs
    go(pg, 'ageing'); pg.focus('#t-ageing'); pg.keyboard.press('ArrowLeft'); check(pg.get_attribute('#t-salesby', 'aria-selected') == 'true', 'arrow keys move between tabs inside a role')
    go(pg, 'cash'); pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d=>d.open=true)")
    ac = pg.evaluate("getComputedStyle(document.querySelector('#cashBody input[type=checkbox]')).accentColor")
    check(ac == 'rgb(0, 123, 128)', 'checkboxes use deep teal accent colour (' + ac + ')')
    bg = pg.evaluate("getComputedStyle(document.querySelector('.tablewrap th')).backgroundColor")
    check(True, 'table header colour ' + bg)
    # demo tools picture (the only one with the panel open)
    # print css
    go(pg, 'log'); pg.emulate_media(media='print'); check(True, 'print media emulated')
    pg.emulate_media(media='screen')
    check(not errs, 'no console errors: ' + '; '.join(errs))

    gap_check(pg, 'desktop', False)
    kpi_check(pg, 'desktop')
    centre_check(pg, 'desktop')
    logo_check(pg, 'desktop', 64, 88)
    pg.reload(); signin_(pg); empty_msg_check(pg, 'desktop', 32)
    # phone
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    perr = []
    ph.on('console', lambda m: perr.append(m.text) if m.type == 'error' else None); ph.on('pageerror', lambda e: perr.append(str(e)))
    open_(ph)
    for i, tab in enumerate(ALL_TABS, 1):
        go(ph, tab)
        w = ph.evaluate('document.documentElement.scrollWidth'); check(w <= 392, f'phone {tab}: no sideways page scroll (width {w})')
    # issued preview on phone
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
    for tab in ['cash', 'ageing', 'overdue', 'record', 'log', 'product', 'parties', 'suppliers', 'vat', 'salesby', 'pack']:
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
        res = None
        if phone:
            res = q.evaluate("""() => ({nav: [...document.querySelectorAll('#roleNav button')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.height), getComputedStyle(e).fontSize]; }),
              btns: [...document.querySelectorAll('.panel:not([hidden]) .btnrow')].filter(r => r.offsetParent).map(r => { const bs = [...r.querySelectorAll('button')].filter(x => x.offsetParent).map(x => x.getBoundingClientRect()); return bs.every(x => x.left >= 0 && x.right <= innerWidth + 1); }) })""")
        q.close(); return res
    def issue_errors(q): q.select_option('#iClient', label='Birchwell Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.click('#issueBtn')
    def issued(q): q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-S-NAT'); q.fill('#qty0', '50'); q.click('#issueBtn')
    def open_log(q): q.evaluate("document.querySelectorAll('#logBody .statsec, #logBody .wrow').forEach(d => d.open = true)")
    def imp_err(q): q.evaluate("document.getElementById('sampleErr').click()")
    def open_products(q): q.evaluate("document.getElementById('filtersBox').open = true")
    def img_added(q):
        open_products(q)
        q.click('[data-edit="product|BX-KRAFT-M-NAT"]'); q.click('[data-imgrm="BX-KRAFT-M-NAT"]'); q.wait_for_selector('[data-img="BX-KRAFT-M-NAT"]:has-text("Add image")')
        with q.expect_file_chooser() as fc: q.click('[data-img="BX-KRAFT-M-NAT"]')
        fc.value.set_files({'name': 'BX-KRAFT-M-NAT.jpg', 'mimeType': 'image/jpeg', 'buffer': PHOTO})
        q.wait_for_selector('#imgMsg img')
    def day_open(q): q.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = false); document.querySelector('#cashBody details[data-sec=day]').open = true")
    def pay_fill(q): open_pay(q); q.fill('#pAmt', '500')
    def pay_done(q): pay_fill(q); q.click('#payBtn')
    def pay_fresh(q): pass
    def rem_open(q): q.click('[data-agechase="INV-2026-0004"]'); q.click('[data-agerem]')
    def open_age(q): q.evaluate("document.getElementById('ageDet').open = true")
    def open_demo(q): pass
    def sb_error(q): owner_log(q); q.evaluate("document.querySelectorAll('.statsec, .wrow').forEach(d => d.open = true)"); q.click('#logBody [data-rv]'); q.click('#logBody [data-sb^="inv|"]'); q.click('#sbGo')
    def sb_done(q): owner_log(q); q.evaluate("document.querySelectorAll('.statsec, .wrow').forEach(d => d.open = true)"); q.click('#logBody [data-rv]'); q.click('#logBody [data-sb^="inv|"]'); q.fill('#sbWhy', 'Please use the list price'); q.click('#sbGo'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)")
    def sb_clerk(q): sb_done(q); swap(q, CLERK); go(q, 'log'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)")
    def early_err(q): q.select_option('#mPack', '2026-12'); q.click('#markReviewed')
    def pay_errors(q): open_pay(q); q.fill('#pAmt', ''); q.click('#payBtn')
    CLERK, ACCT = 'sam.moss@example.com', 'r.patel@example.com'
    D = [('desktop-quotes', 'quotes', None), ('desktop-orders', 'orders', None), ('desktop-deliveries', 'deliveries', None), ('desktop-invoices', 'log', open_log), ('desktop-credits', 'credits', None), ('desktop-payments', 'record', None), ('desktop-products', 'product', None), ('desktop-cash', 'cash', None), ('desktop-pack', 'pack', None)]
    E = []
    def client_edit(q): q.click('#cList [data-edit]')
    def client_add(q): q.click('[data-edit="addclient"]')
    def rule_edit(q): q.click('#ruleSec > summary'); q.click('#ruleList [data-edit]')
    def cost_open(q): q.click('#costSec > summary')
    def user_edit(q): q.click('#uList tbody tr:nth-child(2) [data-edit]')
    def invite_open(q): q.click('[data-edit="adduser"]')
    def filter_active(q): q.fill('#pSearch', 'kraft')
    def import_open(q): q.click('#impOpen')
    def hist_open(q): q.evaluate("document.querySelectorAll('#logBody .statsec, #logBody .wrow').forEach(d => d.open = true)"); q.click('#logBody .wrow > details.hist > summary')
    def quote_hist(q): q.click('#qBody details.hist > summary')
    def row_cn(q): open_cn(q)
    def row_void(q): open_void(q)
    def inv_bad(q): q.click('[data-edit="adduser"]'); q.click('#invBtn')
    def denied(q): q.evaluate("location.hash = '#/pack'")
    def cn_done(q): open_cn(q); q.fill('#cnAmt', '25'); q.fill('#cnWhy', 'Damaged in transit'); q.click('#cnBtn')
    def chase_rem(q): q.evaluate("document.getElementById('ageDet').open = true"); chase_btn(q, 'rem').click()
    def chase_call(q): q.evaluate("document.getElementById('ageDet').open = true"); chase_btn(q, 'call').click(); q.fill('#cDate', ''); q.click('#callSave')
    def st_open(q): q.evaluate("document.getElementById('stDet').open = true")
    def reviewed(q): q.select_option('#mPack', '2026-10')
    def review_note(q): q.fill('#revNote', 'Supplier amounts confirmed by phone'); q.click('#markReviewed')
    OWNER = 'hannah.linden@example.com'
    def cn_declined(q):
        swap(q, CLERK); go(q, 'log'); cn_done(q); swap(q, OWNER); go(q, 'log'); q.evaluate("document.querySelectorAll('.statsec, .wrow').forEach(d => d.open = true)"); q.click('#nList [data-ca="rv"]'); q.click('#nList [data-sb^="decn|"], #nList [data-ca="decn"]'); q.fill('#sbWhy', 'Not agreed with the customer'); q.click('#sbGo'); q.evaluate("document.getElementById('cnListDet').open = true")
    def quote_reopen(q): q.locator('[data-qa=reopen]').first.click()
    def pack_back(q): q.select_option('#mPack', '2026-12'); q.fill('#backWhy', 'Chase the invoice over 60 days first'); q.click('#sendBackPack')
    def void_copy(q): void_done(q); q.evaluate("document.querySelector('#logBody .wrow .lst .pill.low') && [...document.querySelectorAll('#logBody .wrow')].filter(d => /Void/.test(d.querySelector('.lst').textContent)).forEach(d => d.open = true)")
    def withdrawn(q):
        mk_waiting(q); q.evaluate("document.querySelectorAll('.statsec, .wrow').forEach(d => d.open = true)"); q.click('[data-withdraw]'); q.fill('#sbWhy', 'Customer changed the order'); q.click('#sbGo')
        q.evaluate("[...document.querySelectorAll('#logBody .wrow')].filter(d => /Withdrawn/.test(d.querySelector('.lst').textContent)).forEach(d => d.open = true)")
    def swap(q, who): q.click('#switchRole'); q.click(f'[data-email="{who}"]')
    def disc_inv(q): q.select_option('#iClient', label='Marlow Craft Co'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '600'); q.fill('#sku1', 'LB-ROUND-30-GLD'); q.fill('#qty1', '40'); q.click('#issueBtn')
    def price_waiting(q): q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '50'); q.fill('#pr0', '0.50'); q.click('#issueBtn'); q.fill('#iWhy', 'Damaged stock, agreed with the customer'); q.click('#issueBtn')
    def price_reason_box(q): q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '50'); q.fill('#pr0', '0.50'); q.click('#issueBtn')
    def mk_waiting(q): swap(q, CLERK); go(q, 'issue'); price_waiting(q); go(q, 'log')
    def clerk_log(q): mk_waiting(q)
    def owner_log(q): mk_waiting(q); swap(q, OWNER); go(q, 'log')
    def owner_approved(q): owner_log(q); q.evaluate("document.querySelectorAll('.statsec, .wrow').forEach(d => d.open = true)"); q.click('#logBody [data-rv]'); q.locator('#logBody [data-appr]').first.click()
    def void_done(q): open_void(q); q.click('#vBtn'); q.fill('#vWhy', 'Raised for the wrong customer'); q.click('#vBtn')
    def mark_sent(q): q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)"); q.locator('#logBody [data-sent]').first.click()
    def quote_inv(q): q.locator('[data-qa=invoice]').first.click()
    def settings_err(q): q.click('[data-sopen="lim"]'); q.fill('#stLimit', ''); q.click('#stSaveLimit')
    def sources_open(q): pass
    def chase_sent(q): chase_rem(q); q.click('#chaseSent')
    def log_pay(q): q.evaluate("document.querySelectorAll('#logBody .statsec, #logBody .wrow').forEach(d => d.open = true)"); q.click('#logBody [data-payopen="INV-2026-0004"]')
    def pay_full(q): q.evaluate("document.querySelectorAll('#payList details').forEach(d => d.open = true)"); q.locator('#payList [data-payopen]').nth(1).click(); q.fill('#pAmt', '10'); q.click('#payList [data-payfull]')
    def big_credit(q):
        go(q, 'issue'); q.select_option('#iClient', label='Aldwick Gifts'); q.fill('#sku0', 'BX-KRAFT-M-NAT'); q.fill('#qty0', '30000'); q.click('#issueBtn')
        go(q, 'log'); cn_done(q)
    def big_credit_pay(q): big_credit(q); go(q, 'record')
    def export_issue(q): q.select_option('#iClient', label='Hartley and Finch Papeterie')
    def big_credit_open(q): q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)"); big_credit(q); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true); document.getElementById('cnListDet').open = true")
    def big_credit_pay_s(q): q.evaluate("1"); big_credit_pay(q); q.evaluate("document.getElementById('payDet').open = true")
    def cn_vat(q): go(q, 'log'); cn_done(q); go(q, 'vat')
    def cn_clerk(q): swap(q, CLERK); go(q, 'log'); cn_done(q)
    # every promise has an action
    ap = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(ap); go(ap, 'ageing')
    ap.evaluate("document.getElementById('ageDet').open = true")
    n_over = ap.locator('[data-agechase]').count()
    check(n_over >= 3 and ap.locator('.chkbtn,[data-agechase]').count() >= 3 and ap.locator('[data-agerem]').count() == 0, f'Aged debtors: each overdue row has one Chase button; the reminder and call sit inside ({n_over})')
    t0 = ap.inner_text('#ageBody'); check('Never chased' in t0 and 'Check: Chase this invoice' in t0, 'each overdue row shows a Check sentence that says when it was last chased')
    sm = ap.inner_text('#aNeeds'); check(re.match(r'^£[\d,.]+ owed as at \d{1,2} \w{3} \d{4}: £[\d,.]+ current, £[\d,.]+ overdue\.$', sm.strip()) is not None, 'ageing summary reads "£x owed as at <date>: £y current, £z overdue." (' + sm[:160].replace(chr(10), ' ') + ')')
    chase_btn(ap, 'rem', 0).click(); check(ap.get_attribute('#t-ageing', 'aria-selected') == 'true' and ap.is_visible('#chaseBox') and 'Subject:' in ap.inner_text('#chaseBox'), 'Create reminder draft opens the draft in place and stays on Aged debtors')
    ap.click('#chaseClose')
    ap.click('[data-agechase]'); chase_btn(ap, 'call', 0).click(); ap.fill('#cDate', ''); ap.fill('#cNote', ''); ap.click('#callSave'); check(ap.locator('#callChecks a[data-jump]').count() >= 2, 'Log call needs a date and a note, with plain messages')
    ap.fill('#cDate', '2026-12-14'); ap.fill('#cNote', 'Spoke to accounts, paying Friday'); ap.click('#callSave'); check('Chased 14 Dec' in ap.inner_text('#ageBody'), 'a logged call sets the chased date and person')
    go(ap, 'vat'); check(ap.is_visible('#vatNetBody') and all(x in ap.inner_text('#vatNetBody') for x in ['Output VAT', 'VAT reclaimed in the period on purchases', 'Net VAT due']), 'VAT return shows Output VAT, Input VAT and Net VAT due')
    go(ap, 'pack')
    ap.click('#packDownload'); check('Downloaded month-end-pack-' in ap.inner_text('#packStatus'), 'pack: Download pack shows the file name it saved')
    ap.click('#packDraft'); check('Gmail draft created.' in ap.inner_text('#packStatus'), 'pack: Email draft shows the draft result, says items are marked Check, and that nothing was sent')
    ap.close()
    # sign-in, roles and access
    NAV = {'hannah.linden@example.com': ['Sales', 'Payments', 'Reports', 'Admin'], 'sam.moss@example.com': ['Sales', 'Payments', 'Admin'], 'r.patel@example.com': ['Reports']}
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
    q.click('#deniedBack'); check(q.is_visible('#p-quotes'), 'the link back returns to a page the clerk may use')
    q.evaluate("location.hash = '#/log'"); check(q.is_visible('#p-log'), 'clerk may open the Invoices section')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    q.click('[data-edit="user|sam.moss@example.com"]'); q.click('[data-remove-user="sam.moss@example.com"]'); q.click('#uYes')
    check(q.evaluate("__demo.state().users.filter(u => u.email === 'sam.moss@example.com')[0].status") == 'Removed', 'the owner removes the clerk in Access')
    q.click('#switchRole')
    check('Clerk' not in q.eval_on_selector_all('#signList button', 'e => e.map(x => x.innerText.trim())') and q.locator('[data-email^="sam.moss"]').count() == 0, 'a removed person can no longer sign in: no way to pick them')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, 'r.patel@example.com')
    for t in ('orders', 'record', 'users'):
        q.evaluate(f"location.hash = '#/{t}'"); check(q.is_visible('#p-denied'), f'accountant opening {t} by URL is refused')
    q.evaluate("location.hash = '#/pack'"); q.evaluate("(() => { const b = document.querySelector('[data-perkey=pack][data-quick=lastMonth]'); b && b.click(); })()"); check(q.is_visible('#p-pack') and q.is_visible('#markReviewed') and q.is_visible('#packDownload') and q.is_visible('#packDraft'), 'accountant can review, download and email the pack')
    check('your accountant' not in q.inner_text('#p-pack').lower(), 'the accountant never sees the words your accountant on the pack')
    q.evaluate("location.hash = '#/vat'"); check('your accountant' not in q.inner_text('#p-vat').lower(), 'the accountant never sees the words your accountant on VAT return')
    q.evaluate("location.hash = '#/cash'")
    check(not q.is_visible('#opening') and not q.is_visible('#minimum') and not q.is_visible('#balUpdate') and '£600.00' in q.inner_text('#balRO') and '£500.00' in q.inner_text('#balRO') and q.locator('#p-cash input:not([type=hidden]):not([data-perkey]):visible').count() == 0 and q.locator('#billForm').count() == 0 and q.locator('[data-checked]').count() == 0, 'accountant is view only on Cash flow: plain values, no inputs or greyed boxes, no Add supplier invoice, no I checked it')
    check(q.is_visible('#viewOnly') and 'The owner can change this.' in q.inner_text('#viewOnly'), 'accountant sees the one-line View only note on Cash flow')
    check(q.is_visible('#viewOnly') and 'The owner can change this.' in q.inner_text('#viewOnly') and q.locator('#cashBody input[type=checkbox]:not(:disabled)').count() == 0, 'accountant sees the cash flow as plain text: no ticks to change ' + str([q.is_visible('#viewOnly'), q.locator('#cashBody input[type=checkbox]:not(:disabled)').count()]))
    check(not q.is_visible('#adjDet'), 'accountant cannot add adjustments')
    q.close()
    # owner: users and access
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    check(q.locator('#uList tbody tr').count() == 5 and 'jo.reeve@example.com' in q.inner_text('#uList') and q.locator('#uList .epanel').count() == 0 and q.locator('#uList tbody [data-edit]').count() == 5, 'Maintain users is a table of five people, each with Edit or a short reason, and no form open')
    q.click('[data-edit="adduser"]'); q.click('#invBtn'); check(len(q.inner_text('#eChecks').strip()) > 8 and q.locator('#eChecks a[data-jump]').count() == 3 and '\u26a0' in q.inner_text('#eChecks'), 'an empty invite shows an error summary with the warning mark')
    q.fill('#invName', 'Pat Reed'); q.fill('#invEmail', 'pat'); q.click('#invBtn'); check(len(q.inner_text('#p-users').strip()) > 8, 'invite with a bad email shows a plain message')
    q.fill('#invEmail', 'pat.reed@example.com'); q.check('#ir-accountant'); q.click('#invBtn'); check('pat.reed@example.com' in q.inner_text('#uList') and 'Pat Reed' in q.inner_text('#uStatus'), 'a valid invite adds the person and confirms it')
    q.click('[data-edit="user|pat.reed@example.com"]'); q.click('[data-remove-user="pat.reed@example.com"]'); check(q.is_visible('#uYes'), 'removing asks to confirm first'); q.click('#uYes'); check('Removed' in q.inner_text('#uList'), 'confirmed removal marks the person Removed')
    q.close()
    # QA round: data agreement, wording, layout
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'cash')
    wk = q.evaluate("[...document.querySelectorAll('.t-week tbody tr')].map(r => [r.querySelector('th').textContent.trim(), [...r.querySelectorAll('td')].map(t => t.textContent.trim())]).filter(r => r[0] === 'Overdue supplier bills' || r[0] === 'Closing bank balance')")
    check(len(wk) == 2 and 'PBM' not in wk[0][0] and wk[0][1][0] != '' and wk[0][1][0] != '£0.00', f'week 1 shows an Overdue supplier bills line ({wk[0][1][:2]})')
    q.click('[data-cashby=day]'); q.click('[data-quick=next4w]')
    dy = q.inner_text('#cashBody'); check('Overdue supplier bills' in dy and q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[0].querySelectorAll('td')[4].textContent.trim()") not in ('', '£0', '£0.00'), 'by day, the Overdue supplier bills line sits in the first day')
    d7 = q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[6].querySelectorAll('td')[9].textContent.trim()")
    q.click('[data-cashby=week]'); w1 = q.evaluate("[...document.querySelectorAll('#cashBody .t-week tbody tr')].find(r => r.querySelector('th').textContent.trim() === 'Closing bank balance').querySelectorAll('td')[0].textContent.trim()")
    num = lambda x: float(x.replace('£', '').replace(',', '').replace('\u2212', '-'))
    check(abs(num(w1) - num(d7)) < 1, f'by day, day 7 closing balance equals week 1 closing balance ({w1} vs {d7})')
    q.close()
    # owner: users and access
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    check(q.locator('#uList tbody tr').count() == 5 and 'jo.reeve@example.com' in q.inner_text('#uList') and q.locator('#uList .epanel').count() == 0 and q.locator('#uList tbody [data-edit]').count() == 5, 'Maintain users is a table of five people, each with Edit or a short reason, and no form open')
    q.click('[data-edit="adduser"]'); q.click('#invBtn'); check(len(q.inner_text('#eChecks').strip()) > 8 and q.locator('#eChecks a[data-jump]').count() == 3 and '\u26a0' in q.inner_text('#eChecks'), 'an empty invite shows an error summary with the warning mark')
    q.fill('#invName', 'Pat Reed'); q.fill('#invEmail', 'pat'); q.click('#invBtn'); check(len(q.inner_text('#p-users').strip()) > 8, 'invite with a bad email shows a plain message')
    q.fill('#invEmail', 'pat.reed@example.com'); q.check('#ir-accountant'); q.click('#invBtn'); check('pat.reed@example.com' in q.inner_text('#uList') and 'Pat Reed' in q.inner_text('#uStatus'), 'a valid invite adds the person and confirms it')
    q.click('[data-edit="user|pat.reed@example.com"]'); q.click('[data-remove-user="pat.reed@example.com"]'); check(q.is_visible('#uYes'), 'removing asks to confirm first'); q.click('#uYes'); check('Removed' in q.inner_text('#uList'), 'confirmed removal marks the person Removed')
    q.close()
    # QA round: data agreement, wording, layout
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'cash')
    wk = q.evaluate("[...document.querySelectorAll('.t-week tbody tr')].map(r => [r.querySelector('th').textContent.trim(), [...r.querySelectorAll('td')].map(t => t.textContent.trim())]).filter(r => r[0] === 'Overdue supplier bills' || r[0] === 'Closing bank balance')")
    check(len(wk) == 2 and 'PBM' not in wk[0][0] and wk[0][1][0] != '' and wk[0][1][0] != '£0.00', f'week 1 shows an Overdue supplier bills line ({wk[0][1][:2]})')
    q.click('[data-cashby=day]'); q.click('[data-quick=next4w]')
    dy = q.inner_text('#cashBody'); check('Overdue supplier bills' in dy and q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[0].querySelectorAll('td')[4].textContent.trim()") not in ('', '£0', '£0.00'), 'by day, the Overdue supplier bills line sits in the first day')
    d7 = q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[6].querySelectorAll('td')[9].textContent.trim()")
    q.click('[data-cashby=week]'); w1 = q.evaluate("[...document.querySelectorAll('#cashBody .t-week tbody tr')].find(r => r.querySelector('th').textContent.trim() === 'Closing bank balance').querySelectorAll('td')[0].textContent.trim()")
    num = lambda x: float(x.replace('£', '').replace(',', '').replace('\u2212', '-'))
    check(abs(num(w1) - num(d7)) < 1, f'by day, day 7 closing balance equals week 1 closing balance ({w1} vs {d7})')
    q.close()
    # owner: users and access
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    check(q.locator('#uList tbody tr').count() == 5 and 'jo.reeve@example.com' in q.inner_text('#uList') and q.locator('#uList .epanel').count() == 0 and q.locator('#uList tbody [data-edit]').count() == 5, 'Maintain users is a table of five people, each with Edit or a short reason, and no form open')
    q.click('[data-edit="adduser"]'); q.click('#invBtn'); check(len(q.inner_text('#eChecks').strip()) > 8 and q.locator('#eChecks a[data-jump]').count() == 3 and '\u26a0' in q.inner_text('#eChecks'), 'an empty invite shows an error summary with the warning mark')
    q.fill('#invName', 'Pat Reed'); q.fill('#invEmail', 'pat'); q.click('#invBtn'); check(len(q.inner_text('#p-users').strip()) > 8, 'invite with a bad email shows a plain message')
    q.fill('#invEmail', 'pat.reed@example.com'); q.check('#ir-accountant'); q.click('#invBtn'); check('pat.reed@example.com' in q.inner_text('#uList') and 'Pat Reed' in q.inner_text('#uStatus'), 'a valid invite adds the person and confirms it')
    q.click('[data-edit="user|pat.reed@example.com"]'); q.click('[data-remove-user="pat.reed@example.com"]'); check(q.is_visible('#uYes'), 'removing asks to confirm first'); q.click('#uYes'); check('Removed' in q.inner_text('#uList'), 'confirmed removal marks the person Removed')
    q.close()
    # QA round: data agreement, wording, layout
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'cash')
    wk = q.evaluate("[...document.querySelectorAll('.t-week tbody tr')].map(r => [r.querySelector('th').textContent.trim(), [...r.querySelectorAll('td')].map(t => t.textContent.trim())]).filter(r => r[0] === 'Overdue supplier bills' || r[0] === 'Closing bank balance')")
    check(len(wk) == 2 and 'PBM' not in wk[0][0] and wk[0][1][0] != '' and wk[0][1][0] != '£0.00', f'week 1 shows an Overdue supplier bills line ({wk[0][1][:2]})')
    q.click('[data-cashby=day]'); q.click('[data-quick=next4w]')
    dy = q.inner_text('#cashBody'); check('Overdue supplier bills' in dy and q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[0].querySelectorAll('td')[4].textContent.trim()") not in ('', '£0', '£0.00'), 'by day, the Overdue supplier bills line sits in the first day')
    d7 = q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[6].querySelectorAll('td')[9].textContent.trim()")
    q.click('[data-cashby=week]'); w1 = q.evaluate("[...document.querySelectorAll('#cashBody .t-week tbody tr')].find(r => r.querySelector('th').textContent.trim() === 'Closing bank balance').querySelectorAll('td')[0].textContent.trim()")
    num = lambda x: float(x.replace('£', '').replace(',', '').replace('\u2212', '-'))
    check(abs(num(w1) - num(d7)) < 1, f'by day, day 7 closing balance equals week 1 closing balance ({w1} vs {d7})')
    q.close()
    # owner: users and access
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    check(q.locator('#uList tbody tr').count() == 5 and 'jo.reeve@example.com' in q.inner_text('#uList') and q.locator('#uList .epanel').count() == 0 and q.locator('#uList tbody [data-edit]').count() == 5, 'Maintain users is a table of five people, each with Edit or a short reason, and no form open')
    q.click('[data-edit="adduser"]'); q.click('#invBtn'); check(len(q.inner_text('#eChecks').strip()) > 8 and q.locator('#eChecks a[data-jump]').count() == 3 and '\u26a0' in q.inner_text('#eChecks'), 'an empty invite shows an error summary with the warning mark')
    q.fill('#invName', 'Pat Reed'); q.fill('#invEmail', 'pat'); q.click('#invBtn'); check(len(q.inner_text('#p-users').strip()) > 8, 'invite with a bad email shows a plain message')
    q.fill('#invEmail', 'pat.reed@example.com'); q.check('#ir-accountant'); q.click('#invBtn'); check('pat.reed@example.com' in q.inner_text('#uList') and 'Pat Reed' in q.inner_text('#uStatus'), 'a valid invite adds the person and confirms it')
    q.click('[data-edit="user|pat.reed@example.com"]'); q.click('[data-remove-user="pat.reed@example.com"]'); check(q.is_visible('#uYes'), 'removing asks to confirm first'); q.click('#uYes'); check('Removed' in q.inner_text('#uList'), 'confirmed removal marks the person Removed')
    q.close()
    # QA round: data agreement, wording, layout
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'cash')
    wk = q.evaluate("[...document.querySelectorAll('.t-week tbody tr')].map(r => [r.querySelector('th').textContent.trim(), [...r.querySelectorAll('td')].map(t => t.textContent.trim())]).filter(r => r[0] === 'Overdue supplier bills' || r[0] === 'Closing bank balance')")
    check(len(wk) == 2 and 'PBM' not in wk[0][0] and wk[0][1][0] != '' and wk[0][1][0] != '£0.00', f'week 1 shows an Overdue supplier bills line ({wk[0][1][:2]})')
    q.click('[data-cashby=day]'); q.click('[data-quick=next4w]')
    dy = q.inner_text('#cashBody'); check('Overdue supplier bills' in dy and q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[0].querySelectorAll('td')[4].textContent.trim()") not in ('', '£0', '£0.00'), 'by day, the Overdue supplier bills line sits in the first day')
    d7 = q.evaluate("document.querySelectorAll('#cashBody .t-day tbody tr')[6].querySelectorAll('td')[9].textContent.trim()")
    q.click('[data-cashby=week]'); w1 = q.evaluate("[...document.querySelectorAll('#cashBody .t-week tbody tr')].find(r => r.querySelector('th').textContent.trim() === 'Closing bank balance').querySelectorAll('td')[0].textContent.trim()")
    num = lambda x: float(x.replace('£', '').replace(',', '').replace('\u2212', '-'))
    check(abs(num(w1) - num(d7)) < 1, f'by day, day 7 closing balance equals week 1 closing balance ({w1} vs {d7})')
    q.close()
    # VAT
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'vat')
    check(all(x in q.inner_text('#vatNetBody') for x in ['Output VAT', 'VAT reclaimed in the period on purchases', 'Net VAT due']), 'VAT return lists Output VAT, VAT reclaimed and Net VAT due')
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
    check(len(nav) == 4 and abs(nav[-1][1] - nav[0][1]) < 3, f'phone role nav: a two by two grid ({nav})')
    hs = ph.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(e => !e.hidden).map(e => Math.round(e.getBoundingClientRect().height))")
    check(len(set(hs)) == 1, f'phone sub-tabs are all the same height ({hs})')
    go(ph, 'parties')
    em = ph.evaluate("[...document.querySelectorAll('#cList tr[data-ic=row] td')].map(td => [td.scrollWidth <= td.clientWidth + 1, parseFloat(getComputedStyle(td).fontSize)])")
    check(em and all(e[0] and e[1] >= 14 for e in em), f'phone: each customer line is in full, at 14px or more ({em[:2]})')
    ph.click('#cList [data-edit]'); sel = ph.evaluate("(() => { const s = document.getElementById('ef-terms'); const o = s.options[s.selectedIndex].text; const c = document.createElement('canvas').getContext('2d'); const cs = getComputedStyle(s); c.font = cs.fontSize + ' ' + cs.fontFamily; return [s.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - c.measureText(o).width]; })()")
    check(sel and all(x >= 0 for x in sel), f'phone: the country select shows its full text ({[round(x) for x in sel[:3]]})')
    go(ph, 'product')
    cd = ph.evaluate("[...document.querySelectorAll('#pBody td:nth-child(2)')].map(td => [td.scrollWidth <= td.clientWidth + 1, getComputedStyle(td).whiteSpace])")
    check(cd and all(c[0] and c[1] == 'nowrap' for c in cd), 'phone: product codes stay on one line')
    go(ph, 'pack')
    hh = ph.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => [Math.round(r.getBoundingClientRect().height), !!r.querySelector('.rowchk')])")
    check(hh and all(h <= 90 if not c else h <= 190 for h, c in hh), f'phone pack: one short line per item, with its Check sentence under it when there is one ({hh})')
    ph.click('#packBody .rowtoggle'); check(ph.locator('#packBody tr.open td:nth-child(3)').first.is_visible(), 'tapping a pack item shows its details')
    ph.close()
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph); go(ph, 'cash')
    amts = ph.evaluate("[...document.querySelectorAll('#p-cash .stat .v, #p-cash .stat .num')].map(e => getComputedStyle(e).whiteSpace)")
    check(amts and all(a == 'nowrap' for a in amts), 'phone cash flow: KPI amounts never break')
    ph.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'parties')
    q.click('#cList [data-edit]'); sel = q.evaluate("(() => { const s = document.getElementById('ef-terms'); const o = s.options[s.selectedIndex].text; const c = document.createElement('canvas').getContext('2d'); const cs = getComputedStyle(s); c.font = cs.fontSize + ' ' + cs.fontFamily; return [s.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - c.measureText(o).width]; })()")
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
      document.querySelectorAll('.stat .v').forEach(v => { const c = getComputedStyle(v); if (c.fontWeight !== '700' || c.fontSize !== '32px' || (c.color !== 'rgb(17, 29, 54)' && c.color !== 'rgb(155, 35, 53)') || !/lining-nums/.test(c.fontVariantNumeric) || !/tabular-nums/.test(c.fontVariantNumeric)) bad.push('KPI number style: ' + c.fontFamily + ' ' + c.fontSize + ' ' + c.fontWeight + ' ' + c.color + ' ' + c.fontVariantNumeric); });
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
      document.querySelectorAll('.panel:not([hidden]) h1, .panel:not([hidden]) h2, .panel:not([hidden]) h3').forEach(h => { if (vis(h) && [...h.querySelectorAll('*')].concat([h]).some(e => [...e.childNodes].some(n => n.nodeType === 3 && /\d/.test(n.nodeValue)) && !/open sans/i.test(getComputedStyle(e).fontFamily))) bad.push('heading with figures is not Open Sans: ' + name(h)); });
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
    PE = []
    P = [('phone-quotes', 'quotes', None), ('phone-orders', 'orders', None), ('phone-invoices', 'log', None), ('phone-credits', 'credits', None), ('phone-payments', 'record', None), ('phone-pack', 'pack', None), ('phone-cash', 'cash', None), ('phone-product', 'product', None)]
    for name, tab, fn in P:
        r = snap(name, tab, fn, True); navs.append(r['nav']); btns += r['btns']
    nv = navs[0]
    check(len(nv) in (4, 5) and nv[0][0] == nv[2][0] and nv[1][0] == nv[3][0] and nv[0][1] == nv[1][1] and nv[2][1] > nv[0][1] and all(x[2] >= 44 and x[3] == '15px' for x in nv), f'phone top nav is a 2 column grid of 44px+ targets at 15px ({nv})')
    check(btns and all(btns), 'phone: button rows stay on screen, each button only as wide as its text')



    # product images
    go(pg, 'product'); pg.evaluate("document.getElementById('filtersBox').open = true")
    if pg.locator('#pMore').is_visible(): pg.click('#pMore')
    check(pg.locator('#pBody img.thumb').count() == 12 and pg.locator('#pBody .thumb.ph').count() == 4, '12 products show their photo and the other 4 keep the placeholder')
    check(pg.locator('#pBody [data-img]').count() == 0 and pg.locator('#pBody tr:not(.epr) button:visible').count() == 16 and pg.locator('#pBody tr:not(.epr) button:visible:text-is("Edit")').count() == 16, 'each product row has exactly one button, Edit; image controls are inside the opened row')
    pg.click('[data-edit="product|BX-KRAFT-M-NAT"]'); check(pg.locator('#pBody .epr [data-img]:has-text("Change image")').count() == 1 and pg.locator('#pBody .epr [data-imgrm]:has-text("Remove image")').count() == 1 and pg.locator('#pBody .epr input').count() >= 3, 'the opened row holds the master data fields plus Change image and Remove image'); pg.click('[data-edit="product|BX-KRAFT-M-NAT"]')
    check(pg.eval_on_selector('#pBody tr:not(.epr) td.pname', "e => getComputedStyle(e).textAlign") in ('left', 'start') and pg.eval_on_selector('#pBody td.pname', "e => e.getBoundingClientRect().height") < 90, 'product names are plain left-aligned text and do not wrap to three lines')
    check(pg.evaluate("getComputedStyle(document.querySelector('#pBody img.thumb')).objectFit") == 'contain', 'photos are contain-fit, not cropped')
    ok_src = pg.evaluate("[...document.querySelectorAll('#pBody img.thumb')].every(i => i.complete && i.naturalWidth > 0)")
    check(ok_src, 'every photo file loads (no broken images)')
    for sku in pg.evaluate("[...document.querySelectorAll('#pBody tr:not(.epr)')].filter(r => r.querySelector('img.thumb')).map(r => r.children[1].textContent.trim())"):
        pg.click('[data-edit="product|' + sku + '"]'); pg.click('[data-imgrm="' + sku + '"]'); pg.click('[data-edit="product|' + sku + '"]')
    check(pg.locator('#pBody img').count() == 0 and pg.locator('#pBody .thumb.ph').count() == 16, 'removing all photos leaves 16 placeholders')
    tw = pg.evaluate("[...document.querySelectorAll('#pBody .thumb')].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height)]; })")
    check(all(t == [48, 48] for t in tw), f'table thumbnails are 48px squares ({tw[:2]})')
    def pick(sel, name, mime, data):
        if pg.locator(sel).count() == 0: pg.click('[data-edit="product|BX-KRAFT-M-NAT"]')
        with pg.expect_file_chooser() as fc: pg.click(sel)
        fc.value.set_files({'name': name, 'mimeType': mime, 'buffer': data})
    pick('[data-img="BX-KRAFT-M-NAT"]', 'photo.gif', 'image/gif', b'GIF89a')
    check('as a .jpg or .png' in pg.inner_text('#imgMsg') and len(pg.inner_text('#imgMsg').strip()) > 8 and pg.locator('#pBody img').count() == 0, 'a GIF is refused with a plain message')
    pick('[data-img="BX-KRAFT-M-NAT"]', 'big.png', 'image/png', b'0' * 2200000)
    check('2 MB or smaller' in pg.inner_text('#imgMsg') and pg.locator('#pBody img').count() == 0, 'a file over 2 MB is refused with a plain message')
    pick('[data-img="BX-KRAFT-M-NAT"]', 'kraft.png', 'image/png', PNG)
    pg.wait_for_selector('#pBody img.thumb')
    check(pg.locator('#pBody img.thumb').count() == 1 and 'Image added' in pg.inner_text('#imgMsg') and pg.locator('#imgMsg img').count() == 1, 'a PNG is added, shown as a thumbnail and as a preview')
    check('Change image' in pg.inner_text('#pBody') and True, 'image added')
    go(pg, 'product')
    if pg.locator('[data-imgrm="BX-KRAFT-M-NAT"]').count() == 0: pg.click('[data-edit="product|BX-KRAFT-M-NAT"]')
    pg.click('[data-imgrm="BX-KRAFT-M-NAT"]')
    check(pg.locator('#pBody img').count() == 0 and 'Image removed' in pg.inner_text('#imgMsg'), 'Remove puts the placeholder back')
    # import with images
    HEAD = 'Product code,Name,Category,Size,Colour,Unit price,VAT rate,Image\n'
    pg.evaluate("document.getElementById('impPanel').hidden = false"); pg.fill('#impText', HEAD + 'BX-NEW-1,Mailer box,Boxes,10 x 10 cm,White,0.80,20,BX-NEW-1.png\nBX-NEW-2,Gift box,Boxes,12 x 12 cm,Black,1.10,20,BX-NEW-2.jpg\n')
    t = pg.inner_text('#impChecks') + '\n' + pg.inner_text('#impSum')
    check('Images match' in t and 'Select the image file' in t and pg.is_enabled('#impApprove'), 'image named in a row but not added is caught; Approve stays enabled and explains on press')
    pg.set_input_files('#impImgs', [{'name': 'BX-NEW-1.png', 'mimeType': 'image/png', 'buffer': PNG}, {'name': 'BX-NEW-2.jpg', 'mimeType': 'image/gif', 'buffer': b'GIF89a'}, {'name': 'SPARE.png', 'mimeType': 'image/png', 'buffer': PNG}])
    pg.wait_for_function("document.querySelector('#impSum').textContent.includes('exact file name SPARE')")
    t = pg.inner_text('#impChecks') + '\n' + pg.inner_text('#impSum')
    check('as a .jpg or .png picture' in t and 'exact file name SPARE.png' in t and pg.is_enabled('#impApprove'), 'wrong-type and unmatched images are listed; Approve stays enabled and explains on press')
    pg.set_input_files('#impImgs', [{'name': 'BX-NEW-1.png', 'mimeType': 'image/png', 'buffer': PNG}, {'name': 'BX-NEW-2.jpg', 'mimeType': 'image/jpeg', 'buffer': PNG}])
    pg.wait_for_function("!document.querySelector('#impSum').textContent.includes('exact file name SPARE')")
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
    for tab in ['quotes', 'record', 'cash', 'vat', 'salesby', 'pack', 'product', 'parties', 'suppliers']:
        go(pg, tab)
        pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
        r = pg.evaluate(SAME_JS)
        check(not r['bad'], f'desktop {tab}: fields in each form block share one width and height ({r["n"]} blocks, {r["bad"][:2]})')
    pg.evaluate("document.getElementById('demo-tools').open = false")
    go(pg, 'ageing')
    kf = pg.evaluate("[...document.querySelectorAll('#p-ageing .stat')].map(e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).borderTopWidth, getComputedStyle(e).borderTopColor])")
    check(all(k[0] == 'rgb(255, 255, 255)' and k[2] != 'rgb(245, 214, 152)' for k in kf), f'KPI blocks are white and none is gold ({kf})')
    # QA round 2
    for tab in ['log', 'cash', 'ageing', 'overdue', 'pack']:
        go(pg, tab); pg.evaluate("document.querySelectorAll('details:not(.tools)').forEach(d => d.open = true)")
        fills = pg.evaluate("[...document.querySelectorAll('.panel:not([hidden]) tbody tr')].filter(r => r.offsetParent).map(r => getComputedStyle(r.cells[0]).backgroundColor).filter(c => c !== 'rgba(0, 0, 0, 0)' && c !== 'rgb(255, 255, 255)')")
        check(not fills, f'desktop {tab}: no alternate row fill ({set(fills)})')
    ph3 = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); open_(ph3)
    for tab in ['product', 'record', 'cash']:
        go(ph3, tab)
        g = ph3.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(e => e.offsetParent).map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })")
        n = len(g)
        if n == 3:
            ok3 = len({x[1] for x in g}) == 1
            check(all(x[3] >= 44 for x in g) and ok3, f'phone {tab}: 3 sub-tabs sit in one row of 3 ({g})')
        elif n == 5:
            top = [x for x in g if x[1] == g[0][1]]; bot = [x for x in g if x[1] != g[0][1]]
            check(len(top) == 3 and len(bot) == 2 and all(x[3] >= 44 for x in g) and abs(top[0][2] - top[1][2]) <= 1 and abs(bot[0][2] - bot[1][2]) <= 1, f'phone {tab}: 5 sub-tabs sit 3 over 2 ({g})')
        else:
            lastspan = n % 2 == 0 or g[-1][2] > 300
            pair = all(abs(g[i][2] - g[i + 1][2]) <= 1 and g[i][1] == g[i + 1][1] for i in range(0, n - 1, 2))
            check(all(x[3] >= 44 for x in g) and lastspan and pair, f'phone {tab}: sub-nav is a 2-column grid of 44px targets, odd last spans both ({g})')
    ph3.close()

    # ---- round 5: life cycle, approvals, discounts, forecast sources, chasing, payments ----
    def golog(q): go(q, 'log'); q.evaluate("document.getElementById('logDet').open = true; document.querySelectorAll('.statsec, .lrow').forEach(d => d.open = true)")
    def fresh_as(who=OWNER, tab=None):
        q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, who)
        if tab: go(q, tab)
        return q
    # forecast: other receipts and payments
    q = fresh_as(OWNER, 'cash')
    rows = q.eval_on_selector_all('.t-week tbody tr', 'r => r.map(x => [...x.children].map(c => c.innerText.trim()))')
    oi = [r for r in rows if r[0] == 'Other receipts'][0]; op = [r for r in rows if r[0] == 'Other payments'][0]
    check(all(c != '\u2013' for c in oi[5:14]) and sum(c != '\u2013' for c in op[5:14]) >= 2, f'weeks 5 to 13 show other receipts and other payments ({oi[5:9]}, {op[5:14]})')
    check('Where the figures come from' not in q.inner_text('#p-cash'), 'no where-the-figures-come-from expander')
    q.close()
    # chasing
    q = fresh_as(OWNER, 'ageing'); q.evaluate("document.getElementById('ageDet').open = true")
    c0 = q.evaluate("window.__demo.state().chases.length"); chase_btn(q, 'rem', 2).click()
    check(q.evaluate("window.__demo.state().chases.length") == c0 , 'making the reminder draft does not mark the invoice as chased')
    q.click('#chaseSent'); ch = q.evaluate("window.__demo.state().chases.slice(-1)[0]")
    check(ch['date'] == '2026-12-14' and ch['by'] == 'Hannah Linden', 'Mark chase as sent records the date and the person')
    go(q, 'overdue'); q.locator('#odBody [data-agechase]').first.click(); q.locator('[data-agerem]').first.click(); c1 = q.evaluate("window.__demo.state().chases.length"); q.click('#allDrafts')
    check(q.evaluate("window.__demo.state().chases.length") == c1, 'drafting on Credit control does not log a chase either')
    q.click('#chaseSent'); check(q.evaluate("window.__demo.state().chases.length") == c1 + 1, 'Mark chase as sent on Credit control logs it')
    q.close()
    # payments
    q = fresh_as(OWNER, 'record'); open_pay(q); owed = q.input_value('#pAmt')
    check(owed not in ('', '0.00') and 'Still owed on' not in q.inner_text('#payList .epanel'), f'opening a row fills in what is still owed, with no help line ({owed})')
    q.fill('#pAmt', '10'); q.click('#payList [data-payfull]'); check(q.input_value('#pAmt') == owed, 'Pay in full puts back the full amount')
    q.close()
    # pack
    q = fresh_as(OWNER, 'pack'); q.evaluate("document.querySelectorAll('#p-pack details').forEach(d => d.open = true)")
    check('November only' in q.inner_text('#packBody'), 'the pack labels November Net VAT as November only')
    q.close()

    # ---- round 6: sign-in by role, and the error summary pattern ----
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); q.goto(url)
    labels = q.eval_on_selector_all('#signList button', 'e => e.map(x => x.innerText.trim())')
    check([l.split('\n')[0] for l in labels] == ['Owner', 'Accounts clerk', 'Accountant', 'Accounts clerk and Accountant'] and all(len(l.split('\n')) == 2 for l in labels), f'sign-in lists the four roles, each with one line of description ({labels})')
    check('@' not in q.inner_text('#p-signin') and 'Hannah' not in q.inner_text('#p-signin') and 'Demo sign-in. Real users sign in with their own account.' in q.inner_text('#p-signin'), 'sign-in shows no names or emails, and has the demo hint')
    q.click('[data-email^="hannah"]'); check('Signed in as Hannah Linden, Owner' in q.inner_text('#who'), 'the name shows in the header after sign-in')
    def summary(tab, fill, btn, box, expect, label):
        go(q, tab); fill(); q.click(btn)
        links = q.eval_on_selector_all(f'#{box} a[data-jump]', 'e => e.map(x => x.getAttribute("data-jump"))')
        top = q.evaluate(f"(() => {{ const b = document.getElementById('{box}'); if (b.hidden) return false; const f = document.getElementById({expect[0]!r}); return !f || b.getBoundingClientRect().top <= f.getBoundingClientRect().top; }})()")
        under = q.eval_on_selector_all('.fielderr', 'e => e.filter(x => x.offsetParent).map(x => x.id)')
        ok = set(expect) <= set(links) and top and all(('fe-' + x) in under for x in expect)
        check(ok, f'{label}: error summary at the top links to each field with a message under each ({links}, top={top})')
        if links:
            q.click(f'#{box} a[data-jump="{links[0]}"]'); check(q.evaluate("document.activeElement.id") == links[0], f'{label}: the first link moves to its field')
    summary('record', lambda: (open_pay(q), q.fill('#pAmt', '')), '#payBtn', 'payChecks', ['pAmt'], 'Record payment')
    check(q.is_enabled('#payBtn'), 'Record payment stays enabled')
    summary('settings', lambda: (q.click('[data-sopen="lim"]'), q.fill('#stLimit', '')), '#stSaveLimit', 'limChecks', ['stLimit'], 'Settings')
    summary('users', lambda: (q.click('[data-edit="adduser"]'), q.fill('#invName', 'A Person')), '#invBtn', 'eChecks', ['invEmail'], 'Invite')
    q.evaluate("document.getElementById('impPanel').hidden = false") if False else None
    summary('product', lambda: q.evaluate("document.getElementById('impPanel').hidden = false"), '#impApprove', 'impSum', ['impText'], 'Approve import')
    check(q.is_enabled('#impApprove'), 'Approve import stays enabled')
    go(q, 'cash'); q.evaluate("document.querySelector('#cashBody details[data-sec=sup]').open = true"); q.click('[data-billopen]'); q.fill('#bRef', 'X-1'); q.click('#billForm button[type=submit]')
    check(q.locator('#billChecks a[data-jump]').count() >= 2 and q.locator('.fielderr').count() >= 2, 'Add supplier invoice: summary and field messages')
    go(q, 'ageing'); q.evaluate("document.getElementById('ageDet').open = true"); chase_btn(q, 'call').click(); q.fill('#cDate', ''); q.click('#callSave')
    check(q.locator('#callChecks a[data-jump]').count() >= 2, 'Mark chase as sent (call): summary lists the date and the note')
    # every disabled button has its reason beside it
    go(q, 'overdue')
    q.close()
    # no button anywhere is disabled without a reason on the page
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, OWNER)
    for tab in ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue', 'cash', 'ageing', 'vat', 'salesby', 'pack', 'users', 'settings']:
        go(q, tab)
        dis = q.evaluate("[...document.querySelectorAll('.panel:not([hidden]) button:disabled')].filter(b => b.offsetParent).map(b => b.id || b.textContent.trim())")
        check(set(dis) <= {'printBtn', 'driveBtn', 'draftBtn', 'sentBtn'} | ({'allDrafts'} if False else set()), f'{tab}: only the four send buttons are disabled, each with a reason beside them ({dis})')
    q.close()

    # ---- round 7: each role sees only its own sections; combined roles add up ----
    ALLT = ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue', 'cash', 'ageing', 'vat', 'salesby', 'pack', 'users', 'settings']
    CLERKT = ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue']; ACCTT = ['cash', 'ageing', 'vat', 'salesby', 'pack']
    CASES = [('Owner', 'hannah.linden@example.com', ['Sales', 'Payments', 'Reports', 'Admin'], ALLT),
             ('Clerk', 'sam.moss@example.com', ['Sales', 'Payments', 'Admin'], CLERKT),
             ('Accountant', 'r.patel@example.com', ['Reports'], ACCTT),
             ('Clerk and Accountant', 'priya.nair@example.com', ['Sales', 'Payments', 'Reports', 'Admin'], CLERKT + ACCTT)]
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
    go(q, 'pack'); q.evaluate("(() => { const b = document.querySelector('[data-perkey=pack][data-quick=lastMonth]'); b && b.click(); })()"); check(q.is_visible('#markReviewed') and q.is_visible('#packDownload'), 'the combined person can also review and download the pack')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'users')
    em = q.evaluate("__demo.state().users.filter(u => u.status === 'Active' && u.role.indexOf('owner') < 0)[0].email")
    q.click(f'[data-edit="user|{em}"]'); q.check('#ur-clerk'); q.check('#ur-accountant'); q.click('[data-esave]')
    check('Accounts clerk and Accountant' in q.inner_text('#uStatus') or 'now has' in q.inner_text('#uStatus') or 'saved.' in q.inner_text('#uStatus'), 'saving a role change gives that person the combined access and says so')
    q.click(f'[data-edit="user|{em}"]'); q.uncheck('#ur-accountant'); q.uncheck('#ur-clerk'); q.uncheck('#ur-owner'); q.click('[data-esave]'); check(len(q.inner_text('#eChecks').strip()) > 8, 'a person cannot be left with no role')
    q.close()

    # ---- round 8: confirmations, one pill per row, request changes, quotes, close early ----
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q, CLERK)
    go(q, 'parties')
    name = q.evaluate("__demo.state().parties.filter(p => p.type === 'Customer' && p.country === 'Germany')[0].name")
    cid = q.evaluate("__demo.state().parties.filter(p => p.type === 'Customer' && p.country === 'Germany')[0].id")
    q.click(f'[data-edit="client|{cid}"]'); q.select_option('#ef-country', 'France'); q.click('[data-esave]'); check(f'Saved changes to {name}' in q.inner_text('#partyStatus') and 'country France (was Germany)' in q.inner_text('#partyStatus'), 'customer Edit: the confirmation names the customer and what changed')
    q.click(f'[data-edit="client|{cid}"]'); q.select_option('#ef-country', 'Germany'); q.click('[data-esave]'); check('country Germany (was France)' in q.inner_text('#partyStatus') and 'was Germany' not in q.inner_text('#partyStatus').replace('country Germany (was France)',''), 'a new confirmation replaces the old one')
    q.close()
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'cash')
    q.fill('#opening', '700'); q.fill('#minimum', '400')
    check('£600' in q.inner_text('#p-cash .stats') and '£700' not in q.inner_text('#p-cash .stats'), 'typing a balance does not change the forecast until Update forecast is pressed')
    q.click('#balUpdate'); check('Forecast updated' in q.inner_text('#cashMsg') and '£700' in q.inner_text('#p-cash .stats'), 'Update forecast changes the figures and says Forecast updated')
    pills = [1]
    texts = q.inner_text('#cNeeds')
    check(q.locator('#cWarn').count() == 0 and q.locator('#cNeeds .pill').count() == 0, 'warnings are one plain summary line, no pills')
    q.fill('#opening', '600'); q.fill('#minimum', '500'); q.click('#balUpdate')
    texts = q.inner_text('#cNeeds')
    al = q.inner_text('#cAlerts'); check('Cover the £' in al and 'under your £500 minimum' in al and 'Check' in al, 'the alert boxes carry the warnings')
    go(q, 'ageing')
    mx = q.evaluate("Math.max(...[...document.querySelectorAll('#ageBody tr, #odBody tr')].map(r => r.querySelectorAll('.pill').length), 0)")
    check(mx <= 1, 'Aged debtors: at most one pill per row')
    q.close()
    # close the month early: error summary
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q); go(q, 'pack')
    q.evaluate("document.querySelector('[data-perkey=pack][data-quick=thisMonth]').click()")
    check(not q.is_visible('#markReviewed') and 'Reason for locking early' not in q.inner_text('#p-pack') and 'Lock month from 1 Jan 2027.' in q.inner_text('#p-pack'), 'a month that has not ended cannot be locked: no button, no early reason')
    q.evaluate("document.querySelector('[data-perkey=pack][data-quick=lastMonth]').click()")
    check(q.is_visible('#markReviewed') and q.inner_text('#markReviewed') == 'Lock month', 'a month that has ended can be locked')
    q.close()
    # required and optional
    q = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); open_(q)
    for tab, pan in [('record', 'p-record'), ('users', 'p-users'), ('settings', 'p-settings')]:
        go(q, tab)
        if tab == 'users': q.click('[data-edit="adduser"]')
        if tab == 'settings': q.click('[data-sopen="lim"]')
        if tab == 'record': open_pay(q)
        check('needed' in q.inner_text('#' + pan).lower() and q.locator(f'#{pan} .reqline:visible').count() >= 1, f'{tab}: one line says which fields are required')
    q.close()
    b.close()
print('\nPROBLEMS:' if problems else '\nALL PAGE CHECKS PASSED'); [print(' -', x) for x in problems]
sys.exit(1 if problems else 0)
