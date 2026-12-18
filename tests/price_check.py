# Product price edit: owner can edit price and VAT rate in the Edit panel (history logged); clerk sees them read-only; existing documents keep their prices.
import pathlib
from playwright.sync_api import sync_playwright
url = (pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
SKU = 'BX-KRAFT-M-NAT'; bad = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: bad.append(m)
SNAP = """() => { const S = __demo.state(); const out = []; ['quotes','orders','deliveries','invoices'].forEach(k => (S[k] || []).forEach(d => (d.lines || []).forEach(l => out.push([k, d.number || d.id, l.sku, l.unitPence])))); return JSON.stringify(out); }"""
def openp(pg, who):
    pg.goto(url); pg.click(f'[data-email^="{who}"]'); pg.click('#r-office'); pg.click('#t-product')
    pg.click(f'[data-edit="product|{SKU}"]')
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1280, 'height': 900}); openp(pg, 'sam')
    check(pg.locator('#ef-price').count() == 0 and 'Only the owner can change prices.' in pg.inner_text('#pBody .epr'), 'clerk: price and VAT rate are read-only with the quiet line')
    pg = b.new_page(viewport={'width': 1280, 'height': 900}); openp(pg, 'hannah')
    before = pg.evaluate(SNAP)
    check(pg.locator('#ef-price').count() == 1 and pg.locator('#ef-vat').count() == 1, 'owner: unit price and VAT rate are editable in the Edit panel')
    pg.fill('#ef-price', '0'); pg.click('[data-esave]'); check('above zero' in pg.inner_text('#eChecks'), 'owner: a zero price is refused')
    pg.fill('#ef-price', '9.99'); pg.fill('#ef-vat', '20'); pg.click('[data-esave]')
    p1 = pg.evaluate(f"__demo.state().products.find(x => x.sku === '{SKU}')")
    check(p1['pricePence'] == 999, f"owner: new price saved ({p1['pricePence']})")
    check(pg.evaluate(SNAP) == before, 'existing quotes, orders, delivery notes and invoices keep their prices')
    pg.click(f'[data-edit="product|{SKU}"]')
    pg.evaluate("document.getElementById('prodHist').open = true"); h = pg.inner_text('#prodHist')
    check('Hannah' in h and '9.99' in h and 'to' in h and '14 Dec 2026' in h, f'History log records old price, new price, who and when ({h[:140]!r})')
print('\n'.join(bad) if bad else 'ALL PRICE CHECKS PASSED'); raise SystemExit(1 if bad else 0)
