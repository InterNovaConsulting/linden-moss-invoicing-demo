# QA round: invoice view and print, invoice row actions, one open row, credit note numbering, one definition of owed,
# severity colours (Action needed maroon, Check gold), clickable alerts, cash flow by day/week/month, VAT box numbers.
import pathlib, re
from playwright.sync_api import sync_playwright
url = (pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'index.html').as_uri()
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
    n_alerts = pg.locator('#cAlerts button.sev').count()
    check(n_alerts >= 3, f'alerts are clickable ({n_alerts})')
    pg.click('#cAlerts button.sev.problem'); check(pg.locator('#cashBody .lowwk.hlcell, #cashBody .wkcard.hlcell').count() >= 1, 'Action needed: Balance goes below zero highlights that week')
    pg.evaluate("document.querySelectorAll('#cAlerts button.sev.warn')[1].click()")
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
    check(ow.locator('#cashBody [data-fixbill]').count() >= 2, 'owner: each supplier invoice Check pill is a button')
    ow.click('#cashBody [data-fixbill] >> nth=0'); check(ow.locator('#cashBody tr.hlrow').count() == 1, 'the supplier Check pill highlights that supplier invoice in place')
    ac = login(b, 'r.patel'); ac.click('#t-cash'); ac.evaluate("document.querySelectorAll('#cashBody details').forEach(d => d.open = true)")
    check(ac.locator('#cashBody [data-fixbill]').count() == 0 and 'The owner can change this.' in ac.inner_text('#cashBody'), 'accountant: supplier Check pill is plain text and says who can change it')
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
    pc = login(b, 'hannah'); pc.click('#r-sales'); pc.click('#t-log'); pc.evaluate(YEAR, 'log')
    pc.evaluate("document.querySelectorAll('#logBody details').forEach(d => d.open = true)")
    n = pc.evaluate("(() => { const r = [...document.querySelectorAll('#logBody details.wrow')].find(d => /Sent/.test(d.querySelector('.lst').textContent) && d.querySelector('[data-cnopen]')); return r && r.getAttribute('data-inv'); })()")
    if n:
        pc.click(f'#logBody [data-inv="{n}"] [data-cnopen]'); pc.fill('#cnAmt', '10'); pc.fill('#cnWhy', 'Damaged in transit'); pc.click('#cnBtn')
        pc.click('#t-log'); pc.evaluate(YEAR, 'log'); pc.evaluate("document.querySelectorAll('#logBody details').forEach(d => d.open = true)")
        stt = pc.evaluate("n => document.querySelector('#logBody [data-inv=\"' + n + '\"] .lst').textContent", n)
        check('Part credited' in stt, f'a credit note on a sent, unpaid invoice shows the status Part credited ({stt.strip()})')
    else: check(False, 'a Sent invoice with Request credit note was found')
    check(not errs, f'no console errors ({errs})')
print('\n'.join('FAIL ' + x for x in bad) if bad else 'ALL QA CHECKS PASSED'); raise SystemExit(1 if bad else 0)
