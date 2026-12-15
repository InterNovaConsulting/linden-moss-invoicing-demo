"""Edit and add pattern, plus the History log name, at 1280 (mouse) and 390 (touch).
List first; Edit opens one pre-filled panel under its row with one Save changes and one Cancel; one row open at a time;
Add is one button above the list, closed by default; locked rows give a reason; first row is in the first screen at 1280;
every per-item log is called History log and is closed by default.
Run: python3 -I tests/patterns_check.py"""
import pathlib, re, sys
from playwright.sync_api import sync_playwright
import os as _os
exec(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri()
problems = []
def check(c, m):
    if not c: print('FAIL ' + m); problems.append(m)
    else: print('PASS ' + m)
OWNER = 'hannah.linden@example.com'
ROLE_OF = {'record': 'pay', 'log': 'sales', 'quotes': 'sales', 'orders': 'sales', 'deliveries': 'sales', 'credits': 'sales', 'product': 'office', 'parties': 'office', 'suppliers': 'office', 'users': 'office', 'settings': 'office', 'pack': 'reports'}
BAD_NAMES = re.compile(r'decision log|activity log|audit trail|audit log|approval log|history$', re.I)
with sync_playwright() as p:
    b = p.chromium.launch()
    for width, touch in ((1280, False), (390, True)):
        L = f'{width}'
        ctx = b.new_context(viewport={'width': width, 'height': 900 if width > 500 else 844}, locale='en-GB', has_touch=touch, is_mobile=touch)
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.click(f'[data-email="{OWNER}"]')
        def tap(sel):
            (pg.locator(sel).first.tap if touch else pg.locator(sel).first.click)()
        def go(t):
            tap('#r-' + ROLE_OF[t]); tap('#t-' + t)
            if t == 'issue' and pg.locator('#invNew').is_visible(): tap('#invNew')
        go('settings'); check(not pg.evaluate("document.getElementById('ruleSec').open || document.getElementById('costSec').open") and re.search(r'\(\d+\)', pg.inner_text('#ruleSec > summary')) and re.search(r'\(\d+\)', pg.inner_text('#costSec > summary')), f'{L} settings: rules and regular costs are collapsed by default, with counts in the labels')
        check(pg.locator('#limRow [data-sopen]').is_visible() and pg.locator('#cdRow [data-sopen]').is_visible() and not pg.locator('#stSaveLimit').is_visible(), f'{L} settings: one row per setting with its value and Edit, no form open')
        tap('#limRow [data-sopen]'); check(pg.locator('#stSaveLimit').is_visible() and pg.locator('#stSaveCd').is_visible() is False, f'{L} settings: Edit opens that setting in place with one Save'); tap('#limPanel [data-sclose]')
        # --- list first, one open at a time, Save changes and Cancel
        for tab, listsel, kind in (('parties', '#cList', 'client'), ('settings', '#ruleList', 'rule'), ('settings', '#costList', 'cost')):
            go(tab)
            if tab == 'settings': pg.evaluate("document.querySelectorAll('#p-settings details.acc').forEach(d => d.open = false)"); (pg.locator('#ruleSec > summary' if kind == 'rule' else '#costSec > summary').tap if touch else pg.locator('#ruleSec > summary' if kind == 'rule' else '#costSec > summary').click)()
            rows = pg.locator(f'{listsel} .arow')
            check(rows.count() >= 2 and pg.locator(f'{listsel} .epanel').count() == 0, f'{L} {tab} {kind}: list first, no form open by default ({rows.count()} rows)')
            if width == 1280:
                top = pg.evaluate(f"document.querySelector('{listsel} .arow').getBoundingClientRect().top")
                if tab == 'settings':
                    pg.evaluate("document.querySelectorAll('#p-settings details.acc').forEach(d => d.open = false)")
                    sm = pg.evaluate("[...document.querySelectorAll('#ruleSec > summary, #costSec > summary')].map(e => e.getBoundingClientRect().bottom)")
                    check(all(x < 900 for x in sm), f'{L} settings: both groups (with counts) are on the first screen, closed by default ({[round(x) for x in sm]})')
                    pg.evaluate("document.getElementById('%s').open = true" % ('ruleSec' if kind == 'rule' else 'costSec'))
                else:
                    check(top < 900, f'{L} {tab} {kind}: the first row is on the first screen, nothing to scroll past ({round(top)}px)')
            eds = pg.locator(f'{listsel} .arow [data-edit]')
            check(eds.count() >= 1, f'{L} {tab} {kind}: rows have Edit')
            eds.nth(0).scroll_into_view_if_needed(); (eds.nth(0).tap if touch else eds.nth(0).click)()
            panel = pg.locator(f'{listsel} .arow .epanel')
            check(panel.count() == 1 and pg.locator(f'{listsel} .arow').nth(0).locator('.epanel').count() == 1, f'{L} {tab} {kind}: Edit opens one panel directly under its row')
            check(pg.locator(f'{listsel} .epanel [data-esave]').count() == 1 and pg.locator(f'{listsel} .epanel [data-esave]').inner_text() == 'Save changes' and pg.locator(f'{listsel} .epanel [data-ecancel]').count() == 1, f'{L} {tab} {kind}: one Save changes and one Cancel')
            filled = pg.evaluate(f"(() => {{ const f = [...document.querySelectorAll('{listsel} .epanel input[type=text],{listsel} .epanel input[type=email],{listsel} .epanel select')]; if (!f.length) return document.querySelectorAll('{listsel} .epanel input[type=checkbox]:checked').length > 0; return f[0].value !== '' && f.filter(i => i.value !== '').length >= Math.ceil(f.length / 2); }})()")
            check(filled, f'{L} {tab} {kind}: the panel is pre-filled')
            if eds.count() >= 2:
                eds.nth(1).scroll_into_view_if_needed(); (eds.nth(1).tap if touch else eds.nth(1).click)()
                check(pg.locator(f'{listsel} .epanel').count() == 1 and pg.locator(f'{listsel} .arow').nth(0).locator('.epanel').count() == 0, f'{L} {tab} {kind}: only one row is open at a time')
            tap(f'{listsel} .epanel [data-ecancel]')
            check(pg.locator(f'{listsel} .epanel').count() == 0, f'{L} {tab} {kind}: Cancel closes the panel')
        go('users'); urows = pg.locator('#uList tbody tr:not(.epr)')
        check(urows.count() >= 4 and pg.locator('#uList .epanel').count() == 0 and pg.locator('#uList table th').count() == 6, f'{L} users: a table of people with six columns, no form open')
        ueds = pg.locator('#uList [data-edit]'); ueds.nth(1).scroll_into_view_if_needed(); (ueds.nth(1).tap if touch else ueds.nth(1).click)()
        check(pg.locator('#uList tr.epr .epanel').count() == 1 and pg.locator('#uList tr.epr .epanel [data-esave]').inner_text() == 'Save changes' and pg.locator('#uList .epanel [data-ecancel]').count() == 1, f'{L} users: Edit opens one panel under its row with Save changes and Cancel')
        ueds.nth(2).scroll_into_view_if_needed(); (ueds.nth(2).tap if touch else ueds.nth(2).click)(); check(pg.locator('#uList .epanel').count() == 1, f'{L} users: only one row is open at a time')
        tap('#uList .epanel [data-ecancel]'); check(pg.locator('#uList .epanel').count() == 0, f'{L} users: Cancel closes the panel')
        # --- save confirms what changed (client)
        go('parties'); tap('#cList [data-edit]'); pg.fill('#ef-contact', 'Test Contact'); tap('#cList [data-esave]')
        check('Saved changes to' in pg.inner_text('#partyStatus') and 'contact Test Contact' in pg.inner_text('#partyStatus'), f'{L} customers: Save changes confirms what changed')
        # --- add buttons: above the list, top right on desktop, closed by default
        for tab, wrap, lst, key in (('parties', '#cliAddWrap', '#cList', 'addclient'), ('users', '#uAddWrap', '#uList', 'adduser'), ('settings', '#ruleAddWrap', '#ruleList', 'addrule'), ('settings', '#costAddWrap', '#costList', 'addcost')):
            go(tab)
            if tab == 'settings': pg.evaluate("document.querySelectorAll('#p-settings details.acc').forEach(d => d.open = true)")
            btn = pg.locator(f'{wrap} [data-edit="{key}"]')
            check(btn.count() == 1 and pg.locator(f'{lst} .epanel').count() == 0, f'{L} {tab} {key}: one Add button, form closed by default')
            bb = pg.evaluate(f"(() => {{ const b = document.querySelector('{wrap} [data-edit]').getBoundingClientRect(), l = document.querySelector('{lst}').getBoundingClientRect(); return [b.bottom <= l.top + 1, b.right]; }})()")
            check(bb[0] and (width < 500 or bb[1] > width * 0.6 or key == 'adduser'), f'{L} {tab} {key}: the Add button sits above the list' + (', top right (Users: under the summary)' if width > 500 else ''))
            tap(f'{wrap} [data-edit="{key}"]')
            check(pg.locator(f'{lst} .arow.addrow .epanel').count() == 1, f'{L} {tab} {key}: Add opens the form in place')
            tap(f'{lst} .epanel [data-ecancel]')
            check(pg.locator(f'{lst} .epanel').count() == 0, f'{L} {tab} {key}: Cancel closes the add form')
        # --- Record payment: row action in the Invoices list and the list on the Payments received screen
        go('log'); pg.evaluate("document.querySelectorAll('#logBody .statsec, #logBody .lrow').forEach(d => d.open = true)")
        okp = pg.evaluate("[...document.querySelectorAll('#logBody .lrow')].every(d => { const st = d.querySelector('.lst').textContent.replace(/[^A-Za-z ]/g, '').trim(); return !!d.querySelector('[data-payopen]') === ['Sent', 'Part paid', 'Overdue'].includes(st); })")
        check(okp, f'{L} Sales log: Record payment shows only on Sent, Part paid and Overdue invoices')
        pg.evaluate("document.querySelectorAll('#logBody .statsec, #logBody details.lrow').forEach(d => d.open = true)"); tap('#logBody [data-payopen]')
        check(pg.locator('#logBody .lrow[open] .epanel').count() == 1 and pg.input_value('#pAmt') != '' and pg.locator('#payBtn').inner_text() == 'Save payment' and pg.locator('#logBody .epanel [data-payfull]').count() == 1 and pg.locator('#pDate').count() == 1 and pg.locator('#pMethod').count() == 1, f'{L} Sales log: the payment panel is under its row with the owed amount, Pay in full, a date, a method and one Save')
        tap('#logBody .epanel [data-ecancel]'); check(pg.locator('#logBody .epanel').count() == 0, f'{L} Sales log: Cancel closes the payment panel')
        go('record')
        n = pg.locator('#payList details.lrow').count()
        check(n >= 3 and pg.locator('#pInv').count() == 0 and pg.locator('#payList details.lrow [data-payopen]').count() == n and pg.locator('#payList .epanel').count() == 0, f'{L} Payments received: a list of unpaid invoices, each with Record payment, no invoice picker ({n} rows)')
        pg.evaluate("document.querySelectorAll('#payList details').forEach(d => d.open = true)"); tap('#payList [data-payopen]'); check(pg.locator('#payList .epanel').count() == 1 and pg.input_value('#pAmt') != '', f'{L} Payments received: the row opens the same prefilled panel')
        pg.evaluate("document.querySelectorAll('#payList details').forEach(d => d.open = true)"); tap('#payList details.lrow:nth-child(2) [data-payopen]'); check(pg.locator('#payList .epanel').count() == 1 and pg.locator('#payList details.lrow').nth(0).locator('.epanel').count() == 0, f'{L} Payments received: only one row is open at a time')
        tap('#payList .epanel [data-ecancel]')
        # --- locked row shows a reason, not Edit
        go('users'); tap('#uList [data-edit]')
        lock = pg.evaluate("[...document.querySelectorAll('#uList tbody tr')].filter(r => r.querySelector('.lockwhy')).length")
        check(lock >= 1, f'{L} users: a locked row (Removed or only Owner) shows a short reason ({lock})')
        # --- product list: filter row always visible, Clear only when active, no hidden filter box
        go('product')
        check(pg.locator('.filterrow').first.is_visible() and pg.locator('#filtersBox summary').count() == 0, f'{L} products: the filter row is always visible, not collapsed')
        check(not pg.locator('#pClear').is_visible(), f'{L} products: Clear is hidden while no filter is active')
        pg.fill('#pSearch', 'kraft'); check(pg.locator('#pClear').is_visible(), f'{L} products: Clear appears when a filter is active')
        if width < 500:
            check(pg.evaluate("(() => { const a = document.getElementById('pSearch').getBoundingClientRect(), c = document.getElementById('pCat').getBoundingClientRect(); return c.top > a.bottom - 1; })()"), f'{L} products: filters stack on a phone')
        tap('#pClear'); check(pg.input_value('#pSearch') == '' and not pg.locator('#pClear').is_visible(), f'{L} products: Clear empties the filters')
        # --- History log: name, closed by default, count matches
        go('log'); n = pg.locator('#logBody .lrow').count()
        check(n >= 5 and pg.locator('#logBody .lrow > details.hist').count() == n, f'{L} Sales log: every invoice has a History log ({n})')
        check(pg.evaluate("[...document.querySelectorAll('details.hist')].every(d => !d.open)"), f'{L} Sales log: every History log is closed by default')
        pg.evaluate("document.querySelectorAll('#logBody .statsec, #logBody .lrow').forEach(d => d.open = true)")
        h = pg.locator('#logBody .lrow > details.hist').first
        t = h.locator('summary').inner_text(); cnt = h.locator('li').count()
        (h.locator('summary').tap if touch else h.locator('summary').click)()
        check(t == 'History log' and h.locator('li').count() == cnt and cnt >= 1, f'{L} Sales log: the History log opens on tap and lists its entries ({t})')
        for tab, lst in (('quotes', '#qList'), ('orders', '#oList'), ('deliveries', '#dList')):
            go(tab); pg.evaluate("l => document.querySelectorAll(l + ' .statsec, ' + l + ' .wrow').forEach(d => d.open = true)", lst)
            check(pg.locator(lst + ' .wrow > details.hist').count() == pg.locator(lst + ' .wrow').count() and pg.evaluate("l => [...document.querySelectorAll(l + ' details.hist')].every(d => !d.open && /^History log$/.test(d.querySelector('summary').textContent))", lst), f'{L} {tab}: each record has a closed History log')
            hh = pg.locator(lst + ' .wrow > details.hist').first; (hh.locator('summary').tap if touch else hh.locator('summary').click)(); check(hh.locator('li').count() >= 1, f'{L} {tab}: the History log opens and lists its entries')
            check(pg.locator(lst + ' .wrow .chain [data-jump]').count() >= 1, f'{L} {tab}: records link to the others in the chain')
        go('pack'); check(pg.locator('#packHist details.hist').count() == 1 and not pg.evaluate("document.querySelector('#packHist details.hist').open") and pg.locator('#packHist summary').inner_text() == 'History log', f'{L} Month-end pack: a closed History log')
        # whole page: no other name for a per-item log
        bad = []
        for t in ROLE_OF:
            go(t)
            for x in pg.evaluate("[...document.querySelectorAll('#p-" + t + " summary, #p-" + t + " h2, #p-" + t + " h3, #p-" + t + " h4')].map(e => e.textContent.trim())"):
                if BAD_NAMES.search(x): bad.append(f'{t}: {x}')
        check(not bad, f'{L}: no screen calls a per-item log anything but History log ({bad[:3]})')
        check(not errs, f'{L}: no console errors ({errs[:2]})')
        ctx.close()
    b.close()
print('\nALL PATTERN CHECKS PASSED' if not problems else '\nPROBLEMS:\n - ' + '\n - '.join(problems))
sys.exit(1 if problems else 0)
