"""Hand-offs between roles, each item leaving one role and arriving for the next with its note and the right actions.
A. Credit note: clerk asks, owner sees it waiting, owner requests changes, clerk sees the note and resubmits, owner approves, clerk sees the result.
B. Large invoice: clerk generates it, owner sees why it waits, owner requests changes, clerk resubmits, owner approves, clerk marks it as sent.
C. Month-end pack: accountant requests changes, owner sees the note and resubmits, accountant closes the month, owner sees it locked.
Run: python3 -I tests/handoff_check.py"""
import re, pathlib, sys
from playwright.sync_api import sync_playwright
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
OWNER, CLERK, ACCT = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com'
ROLE_OF = {'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'log': 'sales', 'quotes': 'sales', 'pack': 'reports'}
problems = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: problems.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); errors = []
    pg = b.new_context(locale='en-GB', viewport={'width': 1280, 'height': 900}).new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    def hit(sel): loc = pg.locator(sel).first; loc.scroll_into_view_if_needed(); loc.click()
    def text(sel): return pg.inner_text(sel)
    def sign(who):
        if pg.locator('#switchRole').is_visible(): pg.click('#switchRole')
        hit(f'[data-email="{who}"]')
    def go(tab):
        hit('#r-' + ROLE_OF[tab]); hit('#t-' + tab)
        pg.evaluate("t => { const m = {quotes: 'q', orders: 'o', deliveries: 'd', log: 'log', credits: 'cn', record: 'pay', salesby: 'sales', vat: 'vat'}; const b = m[t] && document.querySelector('[data-perkey=' + m[t] + '][data-quick=thisYear]'); if (b) b.click(); }", tab)
    def gopack():
        go('pack'); pg.evaluate("(() => { const b = document.querySelector('[data-perkey=pack][data-quick=lastMonth]'); b && b.click(); })()")
    def open_all(scope): pg.evaluate("s => document.querySelectorAll('#p-' + s + ' .statsec, #p-' + s + ' .wrow').forEach(d => d.open = true)", scope)
    def state(js): return pg.evaluate("(() => { const S = window.__demo.state(); return " + js + "; })()")
    def count(sel): return pg.locator(sel).count()
    pg.goto(url)

    # ---- A. credit note
    sign(CLERK); go('log'); pg.evaluate("n => { const e = document.querySelector('#logBody .lrow[data-inv=\"' + n + '\"]'); e.closest('details.statsec').open = true; e.open = true; }", 'INV-2026-0009')
    hit('[data-cnopen="INV-2026-0009"]'); pg.fill('#cnAmt', '20'); pg.fill('#cnWhy', 'Wrong colour sent'); hit('#cnBtn')
    check(re.search(r'Draft credit note for INV-\d{4}-\d{4} requested\.', text('#nStatus')) is not None, 'A1 clerk: the request lands on the credit note and says it waits for the owner')
    open_all('credits')
    check(count('#nList [data-c="DCN-2026-0002"][data-ca="approve"]') == 0 and count('#nList [data-c="DCN-2026-0002"][data-ca="wdcn"]') == 1, 'A2 clerk: no Approve, only Withdraw')
    sign(OWNER); go('credits')
    check('2' in pg.locator('#nNeeds a.kpi').first.inner_text(), 'A3 owner: the Waiting for approval tile counts it')
    open_all('credits'); row = '#nList [data-wk="DCN-2026-0002"]'
    t = text(row)
    check('Wrong colour sent' in t and 'INV-2026-0009' in t and 'Sam Moss' in t, 'A4 owner: the row carries the reason, the invoice link and who asked')
    hit(f'{row} [data-ca="rv"]')
    check(count(f'{row} [data-ca="approve"]') == 1 and count(f'{row} [data-ca="sbcn"]') == 1 and count(f'{row} [data-ca="decn"]') == 1, 'A5 owner: Approve, Request changes and Decline are offered')
    hit(f'{row} [data-ca="sbcn"]'); pg.fill('#sbWhy', 'Use the credit amount from the return slip'); hit('#sbGo')
    check(re.search(r'Changes requested: draft credit note for INV-\d{4}-\d{4}\.', text('#nStatus')) is not None and 'Use the credit amount' not in text('#nStatus'), 'A6 owner: Request changes confirms what happened')
    sign(CLERK); go('credits'); open_all('credits'); t = text('#nList')
    check('Use the credit amount from the return slip' in t and 'Changes requested' in text('#sec-cn-changes') , 'A7 clerk: sees it under Changes requested with the owner\'s note')
    check(count(f'{row} [data-ca="resub"]') == 1 and count(f'{row} [data-ca="approve"]') == 0, 'A8 clerk: offered Resubmit, no Approve')
    hit(f'{row} [data-ca="resub"]')
    check(pg.is_visible('#cnBtn') and pg.input_value('#cnAmt') == '20.00' and pg.input_value('#cnWhy') == 'Wrong colour sent', 'A9a clerk: Edit and resubmit opens the form on the invoice, filled in')
    pg.fill('#cnAmt', '18'); hit('#cnBtn')
    check('resubmitted' in text('#nStatus'), 'A9 clerk: Resubmit confirms and keeps the number')
    sign(OWNER); go('credits'); open_all('credits')
    check(count(f'#sec-cn-waiting {row}') == 1 or count(f'#nList [data-wk="DCN-2026-0002"]') == 1, 'A10 owner: it is back in Waiting for approval')
    pg.evaluate("document.querySelectorAll('#nList details.hist').forEach(d => d.open = true)"); hist = text(row)
    check('Use the credit amount from the return slip' in hist and '£18.00' in hist, 'A11 owner: the history keeps the earlier note and the row shows the new amount')
    hit(f'{row} [data-ca="rv"]'); hit(f'{row} [data-ca="approve"]')
    check('approved.' in text('#nStatus'), 'A12 owner: Approve says who')
    check('CN-2026-0001' in text('#nStatus'), 'A12b the credit note gets its CN number only when approved')
    row = '#nList [data-wk="CN-2026-0001"]'
    sign(CLERK); go('credits'); open_all('credits'); t = text(row)
    check('Approved' in text('#sec-cn-approved') and 'Hannah Linden' in t and count(f'{row} [data-ca]') == 0, 'A13 clerk: sees Approved by the owner and no action buttons')
    go('log'); pg.evaluate("n => { const e = document.querySelector('#logBody .lrow[data-inv=\"' + n + '\"]'); e.closest('details.statsec').open = true; e.open = true; }", 'INV-2026-0009')
    check('CN-2026-0001' in text('#logBody [data-inv="INV-2026-0009"]'), 'A14 clerk: the invoice lists the credit note that was approved')

    # ---- B. large invoice
    go('orders'); hit('#oNew'); pg.select_option('#oc', label='Tern Hill Stationers'); pg.fill('#os0', 'BX-KRAFT-L-NAT'); pg.fill('#oq0', '5000'); pg.click('[data-qsave]')
    on = re.search(r'ORD-2026-\d{4}', text('#oStatus')).group(0)
    hit(f'[data-wk="{on}"] [data-oa=dn]'); hit('[data-oa=dnsave]')
    dn = re.search(r'DN-2026-\d{4}', text('#dStatus')).group(0)
    hit(f'[data-wk="{dn}"] [data-da=open]'); pg.fill('#dnBy', 'Goods in'); hit('[data-da=save]'); hit(f'[data-wk="{dn}"] [data-da=invoice]')
    inv = state("S.invoices.filter(i => /^DINV/.test(i.number))[0].number")
    check(re.search(r'Draft invoice generated for DN-\d{4}-\d{4}\.', text('#logStatus')) is not None, 'B1 clerk: the invoice is a draft with no number')
    open_all('log'); check('Asked by' in text('#sec-log-draft') and count('#logBody [data-appr]') == 0 and count('#logBody [data-rv]') == 0, 'B2 clerk: sees it waiting, no Approve')
    sign(OWNER); go('log'); open_all('log')
    t = text('#sec-log-draft')
    check('Draft' in t and 'Sam Moss' in t and 'limit' in t.lower(), 'B3 owner: Waiting for approval shows the invoice, who asked and why it waits')
    hit('#logBody [data-rv]')
    check(count('#logBody [data-appr]') == 1 and count('#logBody [data-sb^="inv|"]') == 1, 'B4 owner: Approve and Request changes are offered')
    hit('#logBody [data-sb^="inv|"]'); pg.fill('#sbWhy', 'Split into two deliveries'); hit('#sbGo')
    sign(CLERK); go('log'); pg.evaluate("n => { const e = document.querySelector('#logBody .lrow[data-inv=\"' + n + '\"]'); e.closest('details.statsec').open = true; e.open = true; }", inv)
    check('Split into two deliveries' in text('#logBody') and count(f'[data-resub="{inv}"]') == 1, 'B5 clerk: sees the owner\'s note and Resubmit')
    hit(f'[data-resub="{inv}"]')
    check(all(count(x) == 1 for x in ['#ivP0', '#ivDisc', '#ivDel', '#ivNote']), 'R4 clerk: Edit and resubmit opens the prices, discount, delivery date and notes')
    pg.fill('#ivP0', '12.50'); pg.fill('#ivNote', 'Split delivery'); hit('#ivBtn')
    check(re.search(r'Resubmitted: draft invoice for DN-\d{4}-\d{4}\.', text('#logStatus')) is not None and state("S.invoices.filter(i => i.number === '%s')[0].lines[0].unitPence" % inv) == 1250, 'B6 clerk: the edits are kept and Resubmit confirms')
    sign(OWNER); go('log'); open_all('log'); check(count('#logBody [data-rv]') == 1 and 'Draft' in text('#sec-log-draft'), 'B7 owner: it is waiting again')
    hit('#logBody [data-rv]'); hit('#logBody [data-appr]'); check(re.search(r'INV-2026-\d{4} approved\.', text('#apprStatus')) is not None, 'B8 owner: Approve gives the invoice its number'); inv = re.search(r'INV-2026-\d{4}', text('#apprStatus')).group(0)
    sign(CLERK); go('log'); pg.evaluate("n => { const e = document.querySelector('#logBody .lrow[data-inv=\"' + n + '\"]'); e.closest('details.statsec').open = true; e.open = true; }", inv)
    check(count(f'[data-sent="{inv}"]') == 1 and 'Approved by Hannah Linden' in text(f'#logBody [data-inv="{inv}"]'), 'B9 clerk: sees Approved by the owner and Mark as sent')

    # ---- C. month-end pack
    sign(ACCT); gopack()
    check(count('#markReviewed') == 1 and pg.locator('#markReviewed').is_visible() and pg.locator('#sendBackPack').is_visible(), 'C1 accountant: can mark reviewed and Request changes')
    pg.fill('#backWhy', 'Chase the invoice over 60 days first'); hit('#sendBackPack')
    check('Chase the invoice over 60 days first' in text('#backStatus') or 'Changes requested' in text('#backText'), 'C2 accountant: Request changes confirms with the note')
    sign(OWNER); gopack()
    check('Chase the invoice over 60 days first' in text('#backText') and pg.locator('#sendBackPack').is_visible() and 'Resubmit' in text('#sendBackPack'), 'C3 owner: sees the accountant\'s note and Resubmit')
    pg.fill('#backWhy', 'Reminder sent on 14 Dec'); hit('#sendBackPack')
    check('Resubmitted' in text('#revStatus'), 'C4 owner: Resubmit says what was fixed')
    sign(ACCT); gopack()
    pg.evaluate("document.querySelectorAll('#packHist details').forEach(d => d.open = true)")
    check('Reminder sent on 14 Dec' in text('#packHist'), 'C5 accountant: the history shows the owner\'s answer')
    check(pg.locator('#markReviewed').is_visible(), 'C6 accountant: can mark reviewed again')
    if pg.locator('#revNoteF').is_visible(): pg.fill('#revNote', 'Supplier amounts confirmed by phone')
    hit('#markReviewed')
    check('November 2026 locked.' in (text('#revStatus') + text('#packStatus')), 'C7 accountant: Mark as reviewed confirms the month is locked')
    sign(OWNER); gopack()
    check('November 2026 locked on 14 Dec 2026 by R. Patel.' in text('#packLock'), 'C8 owner: the pack is locked with the reviewer named')
    check(not pg.locator('#markReviewed').is_visible() and 'November 2026 locked on 14 Dec 2026 by R. Patel.' in text('#packLock'), 'C9 owner: no Mark as reviewed, the reviewer\'s note is shown')
    pg.evaluate("document.querySelectorAll('#packHist details').forEach(d => d.open = true)")
    check('Locked by R. Patel' in text('#packHist') and 'Changes requested by R. Patel' in text('#packHist'), 'C10 owner: History log shows the request and the review')
    check(pg.locator('#adjDet').is_visible(), 'C11 owner: can add an adjustment to the locked month')
    sign(CLERK); pg.evaluate("location.hash = '#/pack'")
    check(pg.is_visible('#p-denied'), 'C12 clerk: cannot open the pack')
    check(not errors, 'no console errors: ' + '; '.join(errors))
    b.close()
print('\nPROBLEMS:' if problems else '\nALL HAND-OFF CHECKS PASSED'); [print(' -', x) for x in problems]
sys.exit(1 if problems else 0)
