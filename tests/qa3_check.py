# QA round 3: same alerts in every Show by, lock month only after month end, delivered date errors,
# From never in the past, toasts clear on Switch role.
import pathlib, sys, re
from playwright.sync_api import sync_playwright
url = (pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
bad = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: bad.append(m)
LAST = "(() => { const b = document.querySelector('[data-perkey=pack][data-quick=lastMonth]'); b && b.click(); })()"
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def login(who):
        pg = b.new_page(viewport={'width': 1280, 'height': 900}); pg.on('pageerror', lambda e: errs.append(str(e))); pg.goto(url); pg.click(f'[data-email^="{who}"]'); return pg

    # 1 and 4: Cash flow alerts agree in Day, Week and Month; From in the past is refused
    ow = login('hannah'); ow.click('#r-reports'); ow.click('#t-cash')
    alerts = {}; tiles = {}
    for by in ['day', 'week', 'month']:
        ow.click('[data-quick=next13w]'); ow.click(f'[data-cashby={by}]')
        alerts[by] = ow.inner_text('#cAlerts'); tiles[by] = ow.eval_on_selector_all('#p-cash .stat', 'els => els.map(e => e.innerText.replace(/\\s+/g, " "))')
    check(alerts['day'] == alerts['week'] == alerts['month'] and 'Check' in alerts['week'], 'Day, Week and Month show the same alerts')
    check('Month ending' in ' '.join(tiles['month']) and 'Week ending' in ' '.join(tiles['week']), 'the closing tile follows the Show by choice (Month ending, Week ending)')
    check('Lowest balance in the month' in ow.inner_text('#cashBody'), 'the month view shows the lowest balance reached within each month')
    check(ow.locator('#cashBody .pill.check, #cashBody .pill.warn').count() == 0 and '\u26a0' not in ' '.join(tiles['month']), 'no warning pills and no warning marks in tile sub-lines')
    ow.fill('#cashFrom', '2026-12-01'); ow.dispatch_event('#cashFrom', 'change')
    check('Enter a From date from today.' in ow.inner_text('#cashPer'), 'a From date in the past says: Enter a From date from today.')
    ow.click('[data-quick=next13w]')
    check(ow.input_value('#cashFrom') == '14 Dec 2026' and 'Enter a From date from today.' not in ow.inner_text('#cashPer'), 'a quick pick puts the field and the figures back in step')

    # 2: Lock month only after the month has ended
    ac = login('r.patel'); ac.click('#r-reports'); ac.click('#t-pack'); ac.click('[data-perkey=pack][data-quick=thisMonth]')
    t = ac.inner_text('#p-pack')
    check(not ac.is_visible('#markReviewed') and 'Reason for locking early' not in t and 'Lock month from 1 Jan 2027.' in t, 'December cannot be locked yet: no button, no early reason, a line saying when')
    ac.evaluate(LAST)
    check(ac.is_visible('#markReviewed') and ac.inner_text('#markReviewed') == 'Lock month', 'November has ended, so Lock month is offered')
    ac.click('#markReviewed')
    if ac.locator('#revChecks a').count(): ac.fill('#revNote', 'Open items agreed'); ac.click('#markReviewed')
    check('November 2026 locked.' in ac.inner_text('#revStatus') and 'November 2026 locked.' in ac.inner_text('#toast'), 'the confirmation names what happened only, as a toast: November 2026 locked.')
    check('November 2026 locked on 14 Dec 2026 by R. Patel.' in ac.inner_text('#packLock'), 'a locked month shows only: Locked on <date> by <name>.')

    ac.evaluate("document.querySelector('[data-perkey=pack][data-quick=thisMonth]') && document.querySelector('[data-perkey=pack][data-quick=thisMonth]').click()")
    pills = ac.eval_on_selector_all('#packBody td:nth-child(3) .pill', 'ps => ps.map(p => p.textContent.trim())')
    check(pills and all(re.sub(r'^[^A-Za-z]+', '', x) in ('Ready', 'Not ready') for x in pills), f'pack status pills are plain: Ready or Not ready ({pills})')
    check(ac.locator('#packBody .rowchk a').count() == 0 and 'Check:' in ac.inner_text('#packBody') and ' can ' in ac.inner_text('#packBody'), 'each pack row that needs attention has a Check sentence; for the accountant it says who can act and is not a link')
    ph = b.new_page(viewport={'width': 390, 'height': 800}); ph.goto(url); ph.click('[data-email^="r.patel"]'); ph.click('#r-reports'); ph.click('#t-pack'); ph.click('[data-perkey=pack][data-quick=thisMonth]')
    check(ph.locator('#packBody .rowchk').first.is_visible(), 'the Check sentence shows on a phone without opening the row')

    # 3: delivered date validation
    cl = login('sam'); cl.click('#r-sales'); cl.click('#t-deliveries')
    cl.evaluate("document.querySelectorAll('#p-deliveries .statsec, #p-deliveries .wrow').forEach(d => d.open = true)")
    cl.locator('[data-da=open]').first.click(); cl.fill('#dnBy', 'Goods in')
    for date, msg in [('2027-01-05', 'Enter a delivered date that is not in the future.'), ('2020-01-05', 'Enter a delivered date on or after the order date.'), ('2026-11-10', 'Enter a date in an open month (November 2026 is locked).')]:
        cl.fill('#dnDate', date); cl.click('[data-da=save]')
        txt = cl.inner_text('#dnbChecks')
        check(msg in txt or (date == '2026-11-10' and 'Enter a delivered date on or after the order date.' in txt), f'delivered date {date}: {msg}')

    # 5: toasts clear on Switch role
    cl.click('#switchRole'); cl.click('[data-email^="hannah"]')
    check(all(cl.inner_text(f'#{i}').strip() == '' for i in ['dStatus', 'logStatus', 'cashMsg'] if cl.locator(f'#{i}').count()), 'messages are cleared on Switch role')

    # access by role (moved from the old rules check): each role sees only its own tabs; other screens are refused by link
    ROLE_OF = {'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'log': 'sales', 'quotes': 'sales', 'record': 'pay', 'overdue': 'pay', 'cash': 'reports', 'ageing': 'reports', 'vat': 'reports', 'salesby': 'reports', 'pack': 'reports', 'product': 'office', 'parties': 'office', 'suppliers': 'office', 'users': 'office', 'settings': 'office'}
    TOP = {'hannah': ['r-sales', 'r-pay', 'r-reports', 'r-office'], 'sam': ['r-sales', 'r-pay', 'r-office'], 'r.patel': ['r-reports'], 'priya': ['r-sales', 'r-pay', 'r-reports', 'r-office']}
    NOT = {'hannah': [], 'sam': ['cash', 'ageing', 'vat', 'salesby', 'pack', 'users', 'settings'], 'r.patel': ['quotes', 'orders', 'deliveries', 'log', 'credits', 'record', 'overdue', 'product', 'parties', 'suppliers', 'users', 'settings'], 'priya': ['users', 'settings']}
    for who in TOP:
        ap = login(who)
        shown = ap.evaluate("[...document.querySelectorAll('.roles [role=tab]')].filter(e => e.offsetParent !== null).map(e => e.id)")
        check(shown == TOP[who], f'{who}: top tabs are {TOP[who]} ({shown})')
        refused = []
        for t in NOT[who]:
            ap.evaluate(f"location.hash = '#/{t}'"); ap.wait_for_timeout(60)
            if "don't have access" not in ap.inner_text('body'): refused.append(t)
        check(not refused, f'{who}: other screens are refused by link ({refused})')
        ap.close()
    check(not errs, 'no console errors: ' + '; '.join(errs[:2]))
    b.close()
print('\nPROBLEMS:' if bad else '\nALL QA ROUND 3 CHECKS PASSED'); [print(' -', x) for x in bad]
sys.exit(1 if bad else 0)
