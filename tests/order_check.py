# Top tab order: Sales | Payments | Reports | Admin, with Admin always last, for every role. Payments has the From/To filter at the top.
import pathlib
from playwright.sync_api import sync_playwright
url = (pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
ORDER = ['Sales', 'Payments', 'Reports', 'Admin']
bad = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for who in ('hannah', 'sam', 'r.patel'):
        for w in (1280, 390):
            pg = b.new_page(viewport={'width': w, 'height': 900}); pg.goto(url); pg.click(f'[data-email^="{who}"]')
            names = pg.evaluate("[...document.querySelectorAll('#roleNav button')].filter(e => e.offsetParent).map(e => e.textContent.trim())")
            exp = [x for x in ORDER if x in names]
            if names != exp: bad.append(f'{who} {w}: {names} is not in the order {exp}')
            if 'Admin' in names and names[-1] != 'Admin': bad.append(f'{who} {w}: Admin is not last ({names})')
            if who == 'hannah' and w == 1280:
                pg.evaluate("location.hash='#/record'"); pg.wait_for_timeout(100)
                top = pg.evaluate("(() => { const f = document.getElementById('payPer').getBoundingClientRect().top, k = document.getElementById('rNeeds').getBoundingClientRect().top; return [f < k, document.getElementById('payPer').innerText]; })()")
                if not top[0] or 'Payments dated between' not in top[1]: bad.append(f'Payments filter missing or not above the tiles: {top}')
                n0 = pg.locator('#payBody tr').count()
                pg.click('[data-perkey="pay"][data-quick="lastMonth"]'); pg.wait_for_timeout(100)
                n1 = pg.locator('#payBody tr').count()
                pg.evaluate("document.getElementById('payDet').open = true")
                cnt = pg.text_content('#paySum')
                if f'({n1})' not in cnt: bad.append(f'Payments summary count does not follow the period: {cnt} vs {n1} rows')
                if n1 >= n0 and n0 > 1: bad.append(f'Last month did not narrow the payments list ({n0} -> {n1})')
                pg.fill('#payTo', '2020-01-01'); pg.fill('#payFrom', '2026-02-01'); pg.keyboard.press('Tab'); pg.wait_for_timeout(100)
                if 'The To date must be on or after the From date.' not in pg.inner_text('#payPer'): bad.append('Payments period error text missing')
            pg.close()
print('\n'.join(bad) if bad else 'ALL ORDER CHECKS PASSED'); raise SystemExit(1 if bad else 0)
