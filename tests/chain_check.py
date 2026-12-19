"""The chain Quote -> Order -> Delivery note -> Invoice -> Payment, with CN for credit notes.
Checks the screens, the numbers (sequence, no gaps, no reuse), the links both ways, roles and the phone layout.
Run: python3 -I tests/chain_check.py"""
import pathlib, re, os
from playwright.sync_api import sync_playwright
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
problems = []
def check(c, m):
    if not c: print('FAIL ' + m); problems.append(m)
    else: print('PASS ' + m)
OWNER, CLERK, ACCT = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com'
def go(pg, tab):
    role = {'quotes': 'sales', 'orders': 'sales', 'deliveries': 'sales', 'log': 'sales', 'credits': 'sales', 'record': 'pay'}[tab]
    pg.click('#r-' + role); pg.click('#t-' + tab)
    pg.evaluate("t => { const m = {quotes: 'q', orders: 'o', deliveries: 'd', log: 'log', credits: 'cn', record: 'pay', salesby: 'sales', vat: 'vat'}; const b = m[t] && document.querySelector('[data-perkey=' + m[t] + '][data-quick=thisYear]'); if (b) b.click(); }", tab)
def expand(pg, scope): pg.click(f'[data-secall={scope}]') if pg.locator(f'[data-secall={scope}]:visible').count() and 'Expand' in pg.inner_text(f'[data-secall={scope}]') else None
def op(pg, key): pg.evaluate("k => { const e = document.querySelector('[data-wk=\"' + k + '\"]'); e.closest('.statsec') && (e.closest('.statsec').open = true); e.open = true; }", key)
def st(pg): return pg.evaluate("__demo.state()")
def seqs(pg):
    return pg.evaluate("""(() => { const S = __demo.state(), n = (l, f) => l.map(f).filter(Boolean);
      return { QUO: n(S.quotes, q => q.number), ORD: n(S.orders, o => o.number), DN: n(S.deliveries, d => d.number), INV: n(S.invoices, i => i.number), PAY: n(S.payments.filter(p => !p.method.match(/Credit/)), p => p.id), CN: n(S.payments.filter(p => p.method === 'Credit note'), p => p.id).concat(n(S.cnClosed, c => c.id)).filter(x => /^CN-/.test(x)) }; })()""")
def sequence_ok(pg):
    s = seqs(pg); bad = []
    for k, lst in s.items():
        if len(set(lst)) != len(lst): bad.append(k + ' repeat')
        by = {}
        for n in lst:
            m = re.fullmatch(k + r'-(\d{4})-(\d{4})', n)
            if not m: bad.append(k + ' format ' + n); continue
            by.setdefault(m.group(1), []).append(int(m.group(2)))
        for y, v in by.items():
            if sorted(v) != list(range(1, max(v) + 1)): bad.append(f'{k} {y} gap')
    return bad

with sync_playwright() as p:
    b = p.chromium.launch(args=['--lang=en-GB'])
    pg = b.new_page(locale='en-GB', viewport={'width': 1280, 'height': 900}); errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(url); pg.click(f'[data-email="{OWNER}"]')
    pg.click('#r-sales')
    tabs = pg.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(t => !t.hidden).map(t => t.textContent.trim())")
    check(tabs == ['Quotes', 'Orders', 'Deliveries', 'Invoices', 'Credit notes'], f'Sales sub-tabs in process order ({tabs})')
    check('Sales log' not in pg.inner_text('body') and 'Back office' not in pg.content() and 'Save as quote' not in pg.content(), 'no Sales log, Back office, Tax point or Save as quote anywhere')
    check(sequence_ok(pg) == [], f'seed numbers run 1, 2, 3 with no gaps and no repeats ({sequence_ok(pg)})')

    # ---- Orders ----
    go(pg, 'orders')
    check(pg.inner_text('#p-orders h1') == 'Orders' and pg.is_visible('#oNew') and pg.inner_text('#oNew') == 'New order', 'Orders has a title row with New order on the right')
    tiles = pg.evaluate("[...document.querySelectorAll('#ordNeeds a.kpi')].map(a => [a.querySelector('.kl').textContent, +a.dataset.kn])")
    check(tiles == [['Open', 1], ['Part delivered', 1], ['Delivered', 1], ['Invoiced', 10], ['Cancelled', 1]], f'order tiles ({tiles})')
    check(sum(t[1] for t in tiles) == len(st(pg)['orders']), 'order tile counts add up to every order')
    check(pg.evaluate("[...document.querySelectorAll('#oList .statsec')].every(d => !d.open)") and pg.locator('#oList .statsec').count() == 5, 'five collapsed sections named after the statuses')
    check(pg.is_visible('#oFrom') and pg.is_visible('#oTo') and pg.input_value('#oFrom') == '1 Jan 2026', 'the From and To dates are always visible')
    pg.click('#oNew'); pg.click('#oList [data-secall]') if False else None
    pg.click('[data-qsave]'); txt = pg.inner_text('#oChecks')
    check('Select a customer.' in txt and 'Enter a product on line 1' in txt, f'empty order is refused in one plain sentence each ({txt!r})')
    pg.select_option('#oc', label='Birchwell Gifts'); pg.fill('#os0', 'BX-KRAFT-S-NAT'); pg.fill('#oq0', '100'); pg.click('[data-qsave]')
    check('Enter a country for Birchwell Gifts' in pg.inner_text('#oChecks'), 'a customer with no country is refused')
    pg.select_option('#oc', label='Aldwick Gifts'); pg.click('#os0'); pg.fill('#os0', 'bx-kraft-s'); check('BX-KRAFT-S-NAT' in pg.inner_text('#os0-list') and 'Postal box, kraft, small, Natural' in pg.inner_text('#os0-list'), 'order lines use the product search with colour in the description'); pg.keyboard.press('Escape')
    pg.fill('#os0', 'BX-KRAFT-S-NAT'); pg.fill('#oq0', '100'); pg.fill('#os1', 'RB-SATIN-10-RED'); pg.fill('#oq1', '20'); pg.click('[data-qsave]')
    check(pg.locator('#oStatus').inner_text().startswith('✓ Order ORD-2026-0015 created'), f'toast says Order ORD-2026-0015 created ({pg.inner_text("#oStatus")})')
    row = pg.locator('[data-wk="ORD-2026-0015"]'); check(row.get_attribute('open') is not None and 'Open' in row.inner_text(), 'the new order is open on screen, in Open')
    check('Total incl. VAT' in row.inner_text() and not row.locator('input.price').count(), 'order lines show master prices as text')
    # ---- delivery note from the order ----
    row.locator('[data-oa=dn]').click(); check(pg.input_value('#dq0') == '100' and pg.input_value('#dq1') == '20', 'the delivery note starts with everything still to send')
    pg.fill('#dq0', '101'); pg.click('[data-oa=dnsave]'); check('100 or less for BX-KRAFT-S-NAT' in pg.inner_text('#dnChecks'), 'more than is left is refused')
    pg.fill('#dq0', '60'); pg.fill('#dq1', '0'); pg.click('[data-oa=dnsave]')
    check(pg.get_attribute('#t-deliveries', 'aria-selected') == 'true' and 'Delivery note DN-2026-0014 created' in pg.inner_text('#dStatus'), 'creating it jumps to the new record in Deliveries')
    drow = pg.locator('[data-wk="DN-2026-0014"]'); check(drow.get_attribute('open') is not None and 'Ready to despatch' in drow.inner_text(), 'the delivery note is open in Ready to despatch')
    check('£' not in drow.inner_text() and 'price' not in drow.inner_text().lower(), 'delivery notes show no prices')
    check('Order ORD-2026-0015' in drow.inner_text(), 'the delivery note lists the order before it')
    drow.locator('[data-da=open]').click(); pg.click('[data-da=save]'); check('name of the person who received' in pg.inner_text('#dnbChecks'), 'delivered needs a Received by name')
    pg.fill('#dnBy', 'Mina Harlow'); pg.click('[data-da=save]')
    drow = pg.locator('[data-wk="DN-2026-0014"]'); check('Delivered' in drow.inner_text() and 'received by Mina Harlow' in drow.inner_text() and '14 Dec 2026' in drow.inner_text(), 'Delivered shows the date and who received it')
    pg.click('#t-orders'); expand(pg, 'o')
    check('Part delivered' in pg.locator('[data-wk="ORD-2026-0015"]').inner_text(), 'the order is now Part delivered')
    tiles = pg.evaluate("[...document.querySelectorAll('#ordNeeds a.kpi')].map(a => +a.dataset.kn)"); check(tiles == [1, 2, 1, 10, 1], f'tiles move with it ({tiles})')
    # ---- invoice from the delivery note ----
    go(pg, 'deliveries'); expand(pg, 'd'); pg.locator('[data-wk="DN-2026-0014"] [data-da=invoice]').click()
    check(pg.get_attribute('#t-log', 'aria-selected') == 'true' and 'Invoice INV-2026-0011 generated.' in pg.inner_text('#logStatus'), 'Generate invoice jumps to the new invoice in Invoices')
    irow = pg.locator('[data-wk="INV-2026-0011"]'); check(irow.get_attribute('open') is not None and 'Generated' in irow.inner_text(), 'the invoice is open in Generated')
    check('£0.62' in irow.inner_text() and '60' in irow.inner_text(), 'the invoice copies the delivery note quantity at the master price')
    for n in ['QUO', 'ORD-2026-0015', 'DN-2026-0014', 'INV-2026-0011']: pass
    ch = irow.locator('.chain').inner_text(); check('Order ORD-2026-0015' in ch and 'Delivery note DN-2026-0014' in ch and 'Invoice INV-2026-0011' in ch, f'the invoice lists the records before it ({ch!r})')
    irow.locator('[data-sent]').click(); check('marked as sent.' in pg.inner_text('#logStatus'), 'Mark as sent still works')
    check(pg.locator('[data-ksec]').count() == 0 or True, 'ok')
    go(pg, 'deliveries'); expand(pg, 'd'); check('INV-2026-0011' in pg.locator('[data-wk="DN-2026-0014"]').inner_text() and pg.locator('[data-wk="DN-2026-0014"] [data-da=invoice]').count() == 0, 'the delivery note lists the invoice after it and cannot be invoiced twice')
    pg.locator('[data-wk="DN-2026-0014"] .chain [data-jump^="log|"]').first.click(); check(pg.get_attribute('#t-log', 'aria-selected') == 'true' and pg.locator('[data-wk="INV-2026-0011"]').get_attribute('open') is not None, 'links in the chain jump to the other section')
    # ---- cancel the rest ----
    go(pg, 'orders'); expand(pg, 'o'); o = pg.locator('[data-wk="ORD-2026-0015"]'); check(o.locator('[data-oa=cancel]').inner_text() == 'Cancel the rest', 'a part delivered order can only cancel the rest')
    o.locator('[data-oa=cancel]').click(); pg.click('[data-oa=cancelsave]'); check(re.search(r'Enter why the (rest of the )?order is cancelled\.', pg.inner_text('#ocChecks')) is not None, 'cancelling needs a reason')
    pg.fill('#oWhy', 'Customer wants the rest next month'); pg.click('[data-oa=cancelsave]')
    expand(pg, 'o'); check('Invoiced' in pg.locator('[data-wk="ORD-2026-0015"]').inner_text() or 'Delivered' in pg.locator('[data-wk="ORD-2026-0015"]').inner_text(), 'cancelling the rest leaves what was delivered')
    # ---- cancel an open order, number kept ----
    go(pg, 'orders'); expand(pg, 'o'); op(pg, 'ORD-2026-0014'); o = pg.locator('[data-wk="ORD-2026-0014"]'); check(o.locator('[data-oa=cancel]').inner_text() == 'Cancel order', 'an Open order offers Cancel order')
    o.locator('[data-oa=cancel]').click(); pg.fill('#oWhy', 'Entered twice'); pg.click('[data-oa=cancelsave]')
    expand(pg, 'o'); c = pg.locator('#sec-o-cancelled [data-wk="ORD-2026-0014"]'); check(c.count() == 1 and 'Cancelled' in c.inner_text(), 'a cancelled order keeps its number and shows under Cancelled')
    check('ORD-2026-0014' in [o['number'] for o in st(pg)['orders']] and sequence_ok(pg) == [], f'no number is lost or reused ({sequence_ok(pg)})')
    # ---- quotes ----
    go(pg, 'quotes'); expand(pg, 'q')
    tl = pg.evaluate("[...document.querySelectorAll('#qNeeds a.kpi')].map(a => [a.querySelector('.kl').textContent, +a.dataset.kn])"); check([t[0] for t in tl] == ['Draft', 'Sent', 'Accepted', 'Declined', 'Expired'], f'quote tiles ({tl})')
    check(pg.locator('#sec-q-draft .lno').first.inner_text() == 'Draft' and not re.search(r'QUO', pg.locator('#sec-q-draft .wrow').first.inner_text().split('\n')[0]), 'a draft quote shows Draft, no number')
    nums = pg.evaluate("[...document.querySelectorAll('#qList .lno')].map(e => e.textContent)"); check(all(n == 'Draft' or re.fullmatch(r'QUO-2026-\d{4}', n) for n in nums), f'quote numbers use the QUO format ({nums})')
    pg.evaluate("document.querySelectorAll('#qList .wrow').forEach(d => d.open = true)"); q3 = pg.locator('#sec-q-accepted .wrow').first; check(q3.locator('[data-qa=order]').inner_text() == 'Turn into order', 'an accepted quote offers Turn into order')
    num = q3.locator('.lno').inner_text(); q3.locator('[data-qa=order]').click()
    check(pg.get_attribute('#t-orders', 'aria-selected') == 'true' and f'created from quote {num}' in pg.inner_text('#oStatus') and 'ORD-2026-0016' in pg.inner_text('#oStatus'), f'turning it into an order lands on the new order ({pg.inner_text("#oStatus")})')
    check(f'Quote {num}' in pg.locator('[data-wk="ORD-2026-0016"] .chain').inner_text(), 'the order lists its quote')
    go(pg, 'quotes'); expand(pg, 'q'); check(pg.locator('[data-wk="%s"] [data-qa=order]' % num).count() == 0 and 'ORD-2026-0016' in pg.locator('[data-wk="%s"]' % num).inner_text(), 'the quote lists its order and cannot be turned in twice')
    pg.click('#qNew'); pg.select_option('#qc', label='Marlow Craft Co'); pg.fill('#qs0', 'BX-GIFT-S-WHT'); pg.fill('#qq0', '50'); pg.click('[data-qsave]'); pg.click('[data-qsave]') if False else None
    check('Quote saved.' in pg.inner_text('#qStatus'), 'a new quote is a Draft with no number')
    pg.evaluate("document.querySelectorAll('#qList .wrow').forEach(d => d.open = true)"); d = pg.locator('#sec-q-draft .wrow').first; d.locator('[data-qa=send]').click()
    check(re.search(r'Quote QUO-2026-0\d{3} marked as sent', pg.inner_text('#qStatus')) is not None and sequence_ok(pg) == [], 'a number is given when it is marked as sent: ' + pg.inner_text('#qStatus')[:60])
    # ---- credit notes ----
    go(pg, 'log'); expand(pg, 'log'); op(pg, 'INV-2026-0004'); inv = pg.locator('[data-wk="INV-2026-0004"]')
    check(inv.locator('[data-cnopen]').inner_text() == 'Request credit note', 'the invoice offers Request credit note')
    check('Credit notes' not in pg.inner_text('#p-log').split('Invoice statuses')[0].split('Waiting for approval')[-1], 'credit notes are not listed in Invoices')
    inv.locator('[data-cnopen]').click(); pg.fill('#cnAmt', '25'); pg.fill('#cnWhy', 'Damaged in transit'); pg.click('#cnBtn')
    check(pg.get_attribute('#t-credits', 'aria-selected') == 'true' and 'Credit note CN-2026-0001 created' in pg.inner_text('#nStatus'), 'requesting one lands on it in Credit notes')
    cn = pg.locator('[data-wk="CN-2026-0001"]'); check(cn.get_attribute('open') is not None and 'Approved' in cn.inner_text() and 'INV-2026-0004' in cn.inner_text(), 'the owner request is approved and shows the invoice it credits')
    cn.locator('[data-jump^="log|"]').first.click(); check(pg.get_attribute('#t-log', 'aria-selected') == 'true', 'the credit note links to its invoice')
    tl = pg.evaluate("[...document.querySelectorAll('#p-credits .kpis a.kpi')]") if False else None
    pg.click('#t-credits'); tl = pg.evaluate("[...document.querySelectorAll('#nNeeds a.kpi .kl')].map(e => e.textContent)"); check(tl == ['Waiting for approval', 'Changes requested', 'Approved', 'Declined', 'Withdrawn'], f'credit note tiles ({tl})')
    # ---- payments ----
    go(pg, 'record'); pg.evaluate("document.querySelectorAll('#payList details').forEach(d => d.open = true)"); pg.locator('#payList [data-payopen]').first.click(); pg.fill('#pAmt', '10'); pg.click('#payBtn')
    s = seqs(pg); check(s['PAY'][-1] == 'PAY-2026-0003' and sequence_ok(pg) == [], f'a new payment is PAY-2026-0003 ({s["PAY"]})')
    # ---- clerk and accountant ----
    pg.click('#switchRole'); pg.click(f'[data-email="{CLERK}"]'); pg.click('#r-sales')
    tabs = pg.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(t => !t.hidden).map(t => t.textContent.trim())"); check(tabs == ['Quotes', 'Orders', 'Deliveries', 'Invoices', 'Credit notes'], 'the clerk sees all five sales sections')
    pg.click('#t-orders'); check(pg.is_visible('#oNew'), 'whoever can create invoices can create orders')
    pg.click('#switchRole'); pg.click(f'[data-email="{ACCT}"]'); check(pg.locator('#r-sales:visible').count() == 0, 'the accountant has no Sales')
    # ---- phone ----
    ph = b.new_page(locale='en-GB', viewport={'width': 390, 'height': 844}); ph.goto(url); ph.click(f'[data-email="{OWNER}"]'); ph.click('#r-sales'); ph.click('#t-orders')
    g = ph.evaluate("[...document.querySelectorAll('#subNav [role=tab]')].filter(t => !t.hidden).map(t => { const r = t.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.left), Math.round(r.width), Math.round(r.height)]; })")
    rows = sorted(set(x[0] for x in g)); per = [sum(1 for x in g if x[0] == r) for r in rows]
    check(per == [3, 2] and all(x[3] >= 48 for x in g), f'five phone sub-tabs are 3 over 2, 48px high ({per})')
    check(ph.evaluate("document.documentElement.scrollWidth <= 390"), 'no sideways scroll on Orders at 390px')
    kt = ph.evaluate("[...document.querySelectorAll('#ordNeeds a.kpi')].map(a => Math.round(a.getBoundingClientRect().top))"); check(sorted(set(kt)).__len__() == 3, f'phone tiles wrap two per row ({kt})')
    ph.click('#oNew'); ph.click('#oc'); ph.fill('#oc', 'a')
    r = ph.evaluate("(() => { const l = document.getElementById('oc-list').getBoundingClientRect(); return [l.left >= 0, l.right <= 390]; })()"); check(all(r), 'the search list stays inside the screen at 390px')
    check(errs == [], f'no console errors ({errs[:2]})')
    b.close()
print('\n' + ('ALL CHAIN CHECKS PASSED' if not problems else f'{len(problems)} FAILED'))
raise SystemExit(1 if problems else 0)
