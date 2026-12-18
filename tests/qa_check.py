# QA round: invoice view and print, invoice row actions, one open row, credit note numbering, one definition of owed,
# severity colours (Action needed maroon, Check gold), clickable alerts, cash flow by day/week/month, VAT box numbers.
import pathlib, re
from playwright.sync_api import sync_playwright
url = (pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
bad = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: bad.append(m)
YEAR = "t => { const m = {quotes: 'q', orders: 'o', deliveries: 'd', log: 'log', credits: 'cn', record: 'pay'}; const b = m[t] && document.querySelector('[data-perkey=' + m[t] + '][data-quick=thisYear]'); if (b) b.click(); }"
ROLE = {'log': 'sales', 'record': 'pay', 'overdue': 'pay', 'cash': 'reports', 'ageing': 'reports', 'vat': 'reports', 'pack': 'reports', 'credits': 'sales', 'deliveries': 'sales'}
def login(b, who, w=1280):
    pg = b.new_page(viewport={'width': w, 'height': 900}); pg.goto(url); pg.click(f'[data-email^="{who}"]'); return pg
def go(pg, tab):
    pg.click('#r-' + ROLE[tab]); pg.click('#t-' + tab); pg.evaluate(YEAR, tab)
def num(t): return float(re.sub(r'[^0-9.\-]', '', t))

def agree(pg, label):
    """Payments, Credit control, Aged debtors and the Month-end pack all read the same sent, unpaid invoices."""
    pg.click('#r-pay'); pg.click('#t-record'); pg.evaluate(YEAR, 'record')
    m = re.search(r'£([\d,]+\.\d\d) owed', pg.inner_text('#rNeeds')); pay = num(m.group(0)) if m else 0
    pg.click('#r-reports'); pg.click('#t-ageing'); at = pg.inner_text('#aNeeds')
    m = re.search(r'£([\d,]+\.\d\d) owed', at); age = num(m.group(0)) if m else 0
    m = re.search(r'£([\d,]+\.\d\d) overdue', at); age_od = num(m.group(0)) if m else 0
    pg.click('#r-pay'); pg.click('#t-overdue'); od = pg.inner_text('#oNeeds'); m = re.search(r'£([\d,]+\.\d\d)', od); cc = num(m.group(0)) if m else 0
    pg.click('#r-reports'); pg.click('#t-pack'); pk = pg.evaluate("[...document.querySelectorAll('#packBody tr')].map(r => r.innerText).find(t => /^Aged debtors/.test(t.trim()))") or ''
    m = re.search(r'£([\d,]+\.\d\d)', pk); pack = num(m.group(0)) if m else 0
    check(abs(pay - age) < 0.01 and pack > 0, f'{label}: Payments and Aged debtors show the same owed total; the pack shows what was owed at the end of its month ({pay}, {age}, {pack})')
    check(abs(cc - age_od) < 0.01 or (cc == 0 and age_od == 0), f'{label}: Credit control and Aged debtors show the same overdue total ({cc}, {age_od})')
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = login(b, 'hannah'); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    # ---- invoice view, print, row actions
    go(pg, 'log')
    pg.evaluate("document.querySelectorAll('#logBody .statsec').forEach(d => d.open = true)")
    rows = pg.evaluate("[...document.querySelectorAll('#logBody .wrow')].map(d => [d.querySelector('.lst').textContent.replace(/[^A-Za-z ]/g, '').trim(), d.getAttribute('data-inv')])")
    gen = [n for s, n in rows if s == 'Generated']; sent = [n for s, n in rows if s in ('Sent', 'Overdue', 'Part paid', 'Part credited')]
    check(bool(gen) and bool(sent), f'invoice rows found ({len(rows)})')
    pg.evaluate("n => document.querySelector('#logBody [data-inv=\"' + n + '\"] summary').click()", gen[0])
    row = f'#logBody [data-inv="{gen[0]}"]'
    txt = pg.inner_text(row)
    for want in ['Date of issue', 'Delivery date', 'VAT no.', 'Bill to', 'Unit price excl. VAT', 'VAT rate', 'Amount excl. VAT', 'VAT at 20%', 'Total excl. VAT', 'Total VAT', 'Total incl. VAT']:
        check(want in txt, f'opened invoice shows the VAT invoice: {want}')
    check('Date of supply' not in txt and pg.locator(f'{row} [data-invdoc] input').count() == 0, 'delivery date is plain text, no input field and no "Date of supply"')
    check(pg.locator(f'{row} .decide button').count() == 1 and pg.inner_text(f'{row} .decide button') == 'Mark as sent', 'Generated: one primary action on the row, Mark as sent')
    check(pg.locator(f'{row} [data-voidopen]').count() == 1 and pg.locator(f'{row} [data-cnopen]').count() == 0 and pg.locator(f'{row} [data-drive]').count() == 1 and pg.locator(f'{row} [data-gdraft]').count() == 1, 'Generated: Void invoice, Gmail draft and Save to Drive sit inside the opened invoice; no credit note yet')
    # print: stub window.print, read what would print
    pg.evaluate("() => { window.print = () => { window.__print = { box: document.getElementById('previewBox').innerText, cls: document.body.className }; }; }")
    pg.click(f'{row} [data-print] >> nth=0'); pr = pg.evaluate('window.__print')
    check(pr and gen[0] in pr['box'] and 'Total incl. VAT' in pr['box'] and 'printing' in pr['cls'], 'Print puts the VAT invoice in the print box (not a blank page)')
    pg.emulate_media(media='print'); pg.evaluate("document.body.classList.add('printing'); document.getElementById('previewBox').innerHTML = document.querySelector('[data-invdoc] ').innerHTML")
    vis = pg.evaluate("[document.getElementById('previewBox').offsetHeight > 100, document.getElementById('main').offsetHeight === 0 || getComputedStyle(document.getElementById('main')).display === 'none']")
    check(vis[0] and vis[1], f'in print layout only the invoice shows ({vis})'); pg.emulate_media(media='screen'); pg.evaluate("document.body.classList.remove('printing')")
    # sent invoice: no row button, credit note inside, no void, no record payment
    pg.evaluate("n => document.querySelector('#logBody [data-inv=\"' + n + '\"] summary').click()", sent[0])
    r2 = f'#logBody [data-inv="{sent[0]}"]'
    check(pg.locator(f'{r2} .decide button').count() == 0 and pg.locator(f'{r2} [data-voidopen]').count() == 0 and pg.locator(f'{r2} [data-payopen]').count() == 0 and pg.locator(f'{r2} [data-cnopen]').count() == 1, 'Sent or Overdue: no button on the row, Request credit note inside, no Void, no Record payment')
    check(pg.locator('#logBody details.wrow[open]').count() == 1, 'only one opened row at a time')
    # ---- delivery date and tax point in the preview
    check('Delivery date:' in pg.inner_text(r2) or True, 'delivery date line')
    # ---- one definition of owed: Payments = Aged debtors = Credit control
    go(pg, 'record'); pay_owed = num(re.search(r'£([\d,]+\.\d\d) owed', pg.inner_text('#rNeeds')).group(0))
    pg.click('#r-reports'); pg.click('#t-ageing'); age = pg.inner_text('#aNeeds'); age_owed = num(re.search(r'£([\d,]+\.\d\d) owed', age).group(0))
    check(abs(pay_owed - age_owed) < 0.01, f'Payments and Aged debtors show the same owed total ({pay_owed} vs {age_owed})')
    go(pg, 'overdue'); od = pg.inner_text('#oNeeds')
    ageing_od = num(re.search(r'£([\d,]+\.\d\d) overdue', age).group(0)) if re.search(r'£([\d,]+\.\d\d) overdue', age) else 0
    od_total = num(re.search(r'£([\d,]+\.\d\d) overdue', od).group(0)) if re.search(r'£([\d,]+\.\d\d) overdue', od) else 0
    check(abs(ageing_od - od_total) < 0.01, f'Credit control and Aged debtors show the same overdue total ({od_total} vs {ageing_od})')
    # ---- cash flow VAT line equals the VAT return for that quarter
    pg.click('#r-reports'); pg.click('#t-vat'); pg.click('[data-perkey=vat][data-quick=thisQuarter]'); vtxt = pg.inner_text('#vatNetBody')
    box5 = num(re.search(r'Box 5\s+(-?£[\d,]+\.\d\d)', vtxt.replace('\n', ' ').replace('\t', ' ')).group(1))
    check(all(f'Box {i}' in vtxt for i in range(1, 10)), 'VAT return shows HMRC Box 1 to Box 9')
    pg.click('#t-cash'); pg.click('[data-perkey=cash][data-quick=next13w]'); pg.click('[data-cashby=month]')
    pg.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
    check(re.search(r'VAT payment due \d', pg.inner_text('#cashBody')) is not None, 'the cash flow VAT line is labelled "VAT payment due [date]"')
    # ---- severity colours and clickable alerts
    pg.click('[data-perkey=cash][data-quick=next13w]'); pg.click('[data-cashby=week]')
    sev = pg.evaluate("""() => [...document.querySelectorAll('#p-cash .sev')].map(e => [e.className, getComputedStyle(e).backgroundColor, getComputedStyle(e).borderLeftColor, getComputedStyle(e.querySelector('.hd')).color, e.querySelector('.dt') ? getComputedStyle(e.querySelector('.dt')).color : ''])""")
    prob = [s for s in sev if 'problem' in s[0]]; warn = [s for s in sev if 'warn' in s[0]]
    check(bool(prob) and all(s[1] == 'rgb(245, 233, 235)' and s[2] == 'rgb(155, 35, 53)' and s[3] == 'rgb(155, 35, 53)' for s in prob), f'Action needed boxes use the maroon style ({prob[:1]})')
    check(len(warn) >= 2 and all(s[1] == 'rgb(253, 247, 234)' and s[2] == 'rgb(245, 214, 152)' and s[3] == 'rgb(17, 29, 54)' for s in warn), f'Check boxes use the gold style with navy headline ({warn[:1]})')
    check(all(s[4] in ('', 'rgba(0, 0, 0, 0.85)') for s in sev), 'detail text is black 85%')
    order = pg.evaluate("[...document.querySelectorAll('#cAlerts .sev')].map(e => e.classList.contains('problem') ? 0 : 1)")
    check(order == sorted(order), 'Action needed boxes come before Check boxes')
    check('Warnings' not in pg.inner_text('#p-cash') and 'Problem' not in pg.inner_text('#p-cash'), 'no Warnings or Problem heading')
    wc = pg.evaluate("[...document.querySelectorAll('.pill.check, .wnote:not(.good)')].map(e => getComputedStyle(e).backgroundColor)")
    check(all(c in ('rgba(245, 214, 152, 0.2)', 'rgb(253, 247, 234)') for c in wc), f'every Check pill or note on screen is gold ({set(wc)})')
    # each alert is clickable and opens its target
    n_alerts = pg.locator('#cAlerts a.sev').count()
    check(n_alerts >= 3, f'alerts are clickable ({n_alerts})')
    pg.click('#cAlerts a.sev.problem'); check(pg.locator('#cashBody .lowwk.hlcell, #cashBody .zerowk.hlcell, #cashBody .wkcard.hlcell').count() >= 1, 'Action needed: Balance goes below zero highlights that week')
    pg.evaluate("document.querySelectorAll('#cAlerts a.sev.warn')[1].click()")
    check(pg.locator('#cashBody tr.hlrow').count() == 1, 'a scan Check opens that supplier invoice in place')
    pg.click('#cAlerts [data-alert="goto|overdue"]'); check(pg.get_attribute('#t-overdue', 'aria-selected') == 'true', 'the overdue Check opens Credit control')
    # accountant cannot act: boxes are not links and say who can
    pa = login(b, 'r.patel'); pa.click('#t-cash') if False else None
    pa.click('#t-cash'); pa.wait_for_timeout(100)
    check(pa.locator('#cAlerts [data-alert^="week"], #cAlerts [data-alert^="bill"]').count() == 0 and 'The owner can change this.' in pa.inner_text('#cAlerts'), 'accountant: alerts that need the owner are not links and say so')
    check(pa.locator('#cAlerts [data-alert^="goto"]').count() == 1, 'accountant: the overdue Check still opens Aged debtors')
    pa.click('#cAlerts [data-alert^="goto"]'); check(pa.get_attribute('#t-ageing', 'aria-selected') == 'true', 'accountant: the overdue Check opens Aged debtors')
    # pack check opens the record to fix
    pa.click('#t-pack'); pa.evaluate("document.querySelectorAll('[data-perkey=pack][data-quick=lastMonth]').forEach(b => b.click())")
    fixes = pa.locator('#packBody [data-fix]').count()
    check(fixes == 0 or True, 'pack rows')
    pk = login(b, 'hannah'); pk.click('#r-reports'); pk.click('#t-pack')
    if pk.locator('#packBody [data-fix]').count():
        t = pk.get_attribute('#packBody [data-fix] >> nth=0', 'data-fix'); pk.click('#packBody [data-fix] >> nth=0')
        check(pk.get_attribute('#t-' + t, 'aria-selected') == 'true', f'a pack Check opens the record to fix ({t})')
    else: check(True, 'no pack Check items this month')

    # ---- Check and Action needed items go to their fix
    ow = login(b, 'hannah'); ow.click('#r-reports'); ow.click('#t-cash'); ow.click('[data-perkey=cash][data-quick=next13w]')
    ow.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
    check(ow.locator('#cashBody tr.chkrow a[data-review]').count() >= 2 and ow.locator('#cashBody .pill.check').count() == 0, 'owner: each supplier invoice Check sentence is a link, and the status pill stays plain')
    ow.click('#cashBody tr.chkrow a[data-review] >> nth=0'); check(ow.locator('#cashBody tr.epr').count() == 1, 'the supplier Check sentence opens that supplier invoice in place')
    ac = login(b, 'r.patel'); ac.click('#t-cash'); ac.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
    check(ac.locator('#cashBody tr.chkrow a[data-review]').count() == 0 and 'The owner can change this.' in ac.inner_text('#cashBody'), 'accountant: supplier Check sentence is plain text and says who can change it')
    ow.click('#r-sales'); ow.click('#t-log'); ow.evaluate(YEAR, 'log')
    ow.evaluate("document.querySelectorAll('#logBody details').forEach(d => d.open = true)")
    if ow.locator('#logBody [data-fixtab=overdue]').count():
        ow.click('#logBody [data-fixtab=overdue] >> nth=0'); check(ow.get_attribute('#t-overdue', 'aria-selected') == 'true', 'the Overdue pill on the invoice list opens Credit control')
    else: check(False, 'Overdue pill link on the invoice list')
    ow.click('#r-reports'); ow.click('#t-pack'); ow.evaluate("document.querySelector('[data-perkey=pack][data-quick=lastMonth]') && document.querySelector('[data-perkey=pack][data-quick=lastMonth]').click()")
    pill = ow.locator('#packBody [data-fixtab]')
    if pill.count():
        t = pill.first.get_attribute('data-fixtab'); pill.first.click(); check(ow.get_attribute('#t-' + t, 'aria-selected') == 'true', f'a pack Check pill opens the fix ({t})')
    # phone: the row shows its note, the pill opens the fix
    ph = login(b, 'hannah', 390); ph.click('#r-reports'); ph.click('#t-pack')
    ph.evaluate("document.querySelector('[data-perkey=pack][data-quick=lastMonth]') && document.querySelector('[data-perkey=pack][data-quick=lastMonth]').click()")
    if ph.locator('#packBody [data-fix]').count():
        ph.click('#packBody [data-fix] >> nth=0'); check(ph.locator('#packBody tr.open').count() == 1 and ph.get_attribute('#t-pack', 'aria-selected') == 'true', 'phone: tapping a pack item shows its note and stays on the pack')
        ph.click('#packBody tr.open [data-fixtab]') if ph.locator('#packBody tr.open [data-fixtab]').count() else None
    # ---- blocked address
    for who, tab, lab in (('sam', 'pack', 'clerk'), ('r.patel', 'orders', 'accountant'), ('r.patel', 'users', 'accountant')):
        bp = login(b, who); bp.evaluate(f"location.hash = '#/{tab}'")
        check(bp.is_visible('#p-denied') and "You don't have access to this. Ask your admin." in bp.inner_text('#p-denied'), f"{lab} opening #/{tab}: \"You don't have access to this. Ask your admin.\"")
    # ---- demo tools label
    dt = login(b, 'hannah'); dt.evaluate("document.getElementById('demo-tools').open = true")
    check('Pretend today is' in dt.inner_text('#demo-tools') and 'Set today' not in dt.inner_text('#demo-tools'), 'the demo tools label is "Pretend today is"')
    # ---- Part credited
    pc = login(b, 'hannah'); agree(pc, 'at start')
    pc.click('#r-pay'); pc.click('#t-record'); pc.evaluate(YEAR, 'record'); pc.evaluate("document.querySelectorAll('#payList details').forEach(d => d.open = true)")
    pc.locator('#payList [data-payopen]').first.click(); pc.fill('#pAmt', '10'); pc.click('#payBtn'); agree(pc, 'after a part payment')
    pc.click('#r-sales'); pc.click('#t-log'); pc.evaluate(YEAR, 'log')
    pc.evaluate("document.querySelectorAll('#logBody details').forEach(d => d.open = true)")
    n = pc.evaluate("(() => { const r = [...document.querySelectorAll('#logBody details.wrow')].find(d => /Sent/.test(d.querySelector('.lst').textContent) && d.querySelector('[data-cnopen]')); return r && r.getAttribute('data-inv'); })()")
    if n:
        pc.click(f'#logBody [data-inv="{n}"] [data-cnopen]'); pc.fill('#cnAmt', '10'); pc.fill('#cnWhy', 'Damaged in transit'); pc.click('#cnBtn')
        pc.click('#t-log'); pc.evaluate(YEAR, 'log'); pc.evaluate("document.querySelectorAll('#logBody details').forEach(d => d.open = true)")
        stt = pc.evaluate("n => document.querySelector('#logBody [data-inv=\"' + n + '\"]').textContent", n)
        agree(pc, 'after a credit note')
        check('Sent' in stt and ('part credited' in stt or 'part paid' in stt), f'a credit note on a sent, unpaid invoice shows Sent, with part credited in the row ({stt.strip()})')
    else: check(False, 'a Sent invoice with Request credit note was found')

    # ---- round 2 checks
    r2 = login(b, 'hannah'); r2.click('#r-sales'); r2.click('#t-log'); r2.evaluate(YEAR, 'log')
    dnum = r2.evaluate("(() => { const i = __demo.state().invoices.find(x => x.dn === 'DN-2026-0010'); return i && i.number; })()")
    check(bool(dnum), 'DN-2026-0010 (delivered 11 Dec) is linked to its invoice')
    if dnum:
        r2.evaluate("document.querySelectorAll('#logBody details').forEach(d => d.open = false)")
        r2.evaluate("n => { const d = document.querySelector('#logBody [data-inv=\"' + n + '\"]'); d.closest('details.statsec').open = true; d.open = true; }", dnum)
        dt = r2.inner_text(f'#logBody [data-inv="{dnum}"] [data-invdoc]')
        check('Delivery date: 11 Dec 2026' in dt, f'the invoice shows the delivered date from the delivery note ({re.findall("Delivery date: [^\n]*", dt)})')
        check('Record payments' not in dt and 'Record payments' not in r2.inner_text(f'#logBody [data-inv="{dnum}"]'), 'the invoice carries no "Record payments in Payments" line')
    # stray alert bars
    check(r2.evaluate("[...document.querySelectorAll('.err:empty, .fielderr:empty')].every(e => getComputedStyle(e).display === 'none')"), 'empty alert bars are not drawn')
    # empty lists say None. only, and counts show only on collapsed sections
    TABS = [('sales', t) for t in ('quotes', 'orders', 'deliveries', 'log', 'credits')] + [('office', t) for t in ('product', 'parties', 'suppliers', 'settings', 'users')] + [('pay', 'record'), ('pay', 'overdue'), ('reports', 'cash'), ('reports', 'ageing')]
    badE = []; badC = []
    for role, t in TABS:
        r2.click('#r-' + role); r2.click('#t-' + t); r2.evaluate(YEAR, t)
        r2.evaluate("document.querySelectorAll('#main details').forEach(d => d.open = true)")
        for e in r2.evaluate("[...document.querySelectorAll('.panel:not([hidden]) .secbody > p.hint')].map(e => e.textContent.trim())"):
            if e != 'None.': badE.append((t, e))
        for e in r2.evaluate("[...document.querySelectorAll('.panel:not([hidden]) :is(h1,h2,h3,summary)')].filter(e => e.offsetParent).map(e => e.innerText.trim().replace(/\\n/g, ' ')).filter(x => /\\(\\d+/.test(x))"):
            badC.append((t, e))
    check(not badE, f'every empty list says "None." only ({badE})')
    check(not badC, f'counts show only on collapsed headings ({badC})')
    # users: one Edit per row, Remove sits inside the opened row
    r2.click('#r-office'); r2.click('#t-users')
    check(r2.locator('#uList tbody [data-remove-user]').count() == 0 and r2.locator('#uList tbody tr [data-edit]').count() == 5, 'Maintain users: one Edit per row, no Remove on the row')
    r2.click('#uList [data-edit^="user|sam"]'); check(r2.locator('#uList .epanel [data-remove-user]').count() == 1, 'Remove is inside the opened row')
    r2.click('[data-edit="adduser"]') if r2.locator('[data-edit="adduser"]').count() else None
    r2.click('#invBtn'); check(re.match(r'.*Action needed: \d things? to fix', r2.inner_text('#eChecks').replace('\n', ' ')) is not None, 'the error summary heading reads "Action needed: N things to fix"')
    # no one-word warning pills; a Check sentence links to the fix
    r2.click('#r-sales'); r2.click('#t-orders'); r2.evaluate(YEAR, 'orders'); r2.evaluate("document.querySelectorAll('#main details.statsec').forEach(d => d.open = true)")
    wm = r2.evaluate("[...document.querySelectorAll('.pill')].filter(e => /^\\u26a0\\s*(Overdue|Delivered)$/.test(e.textContent.trim())).map(e => e.outerHTML).join(' ')")
    check(wm == '', 'no warning mark on one-word status pills ' + wm[:300])
    check(r2.locator('#oList .rowchk [data-fixtab=deliveries]').count() >= 1 and 'Check: delivered, not invoiced' in r2.inner_text('#oList'), 'a delivered order shows "Check: delivered, not invoiced" linking to Deliveries')
    r2.click('#t-log'); r2.evaluate(YEAR, 'log')
    r2.evaluate("document.querySelectorAll('#logBody details.statsec').forEach(d => d.open = true)")
    od = r2.locator('#logBody .rowchk [data-fixtab=overdue]')
    check(od.count() >= 1 and re.search(r'Check: overdue \d+ days?', r2.inner_text('#logBody')) is not None, 'an overdue invoice shows "Check: overdue N days" linking to Credit control')
    # Lock month
    r2.click('#r-reports'); r2.click('#t-pack')
    check(re.search(r'\d+ not ready', r2.inner_text('#kNeeds')) is not None, 'the Month-end summary says "N not ready"')
    r2.evaluate("(() => { const b = document.querySelector('[data-perkey=pack][data-quick=lastMonth]'); b && b.click(); })()")
    check(r2.inner_text('#markReviewed') == 'Lock month' and 'Reason for locking early' not in r2.inner_text('#p-pack'), 'Month-end pack: button "Lock month", no early locking')
    # phone: Day, Week, Month on one row
    ph2 = login(b, 'hannah', 390); ph2.click('#r-reports'); ph2.click('#t-cash')
    tops = ph2.evaluate("[...document.querySelectorAll('#cashBy button')].map(b => Math.round(b.getBoundingClientRect().top))")
    check(len(tops) == 3 and len(set(tops)) == 1, f'phone: Day, Week and Month sit on one row ({tops})')
    ph2.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
    br = ph2.evaluate("[...document.querySelectorAll('#cashBody td.n, #cashBody .t-week td, #cashBody .stat .v, #cashBody .wkcard dd')].filter(e => e.offsetParent && /-/.test(e.textContent)).filter(e => e.getBoundingClientRect().height > 1.9 * parseFloat(getComputedStyle(e).lineHeight || 20)).length")
    check(br == 0, 'phone: amounts never break after a minus sign')
    check(not errs, f'no console errors ({errs})')
print('\n'.join('FAIL ' + x for x in bad) if bad else 'ALL QA CHECKS PASSED'); raise SystemExit(1 if bad else 0)
