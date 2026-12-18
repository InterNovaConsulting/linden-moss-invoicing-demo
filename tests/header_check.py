# Every table header cell, on every screen for the owner, must be the navy #111D36 bar with white bold text.
import pathlib
from playwright.sync_api import sync_playwright
url = (pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
tabs = ['quotes','orders','deliveries','log','credits','product','parties','suppliers','record','overdue','cash','ageing','vat','salesby','pack','users','settings']
JS = """() => [...document.querySelectorAll('.panel:not([hidden]) thead th')].filter(e => e.offsetParent && !e.closest('[hidden]')).map(e => { const c = getComputedStyle(e); return [e.closest('table').className + ' ' + e.textContent.trim().slice(0, 20), c.backgroundColor, c.color, c.fontWeight]; })"""
bad = []; n = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (1280, 390):
        pg = b.new_page(viewport={'width': w, 'height': 900}); pg.goto(url); pg.click('[data-email^="hannah"]')
        for t in tabs:
            pg.evaluate(f"location.hash='#/{t}'"); pg.wait_for_timeout(80)
            pg.evaluate("document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true)")
            for name, bg, col, fw in pg.evaluate(JS):
                n += 1
                if bg != 'rgb(17, 29, 54)' or col != 'rgb(255, 255, 255)' or int(fw) < 700: bad.append(f'{w} {t}: {name} {bg} {col} {fw}')
print('headers checked:', n)
print('\n'.join(bad) if bad else 'ALL HEADER CHECKS PASSED'); raise SystemExit(1 if bad or not n else 0)
