# Changing From and To changes every number on Sales analysis, VAT summary and the Month-end pack, and a period that has ended shows final results.
import sys, pathlib, re
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri()
problems = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: problems.append(m)
def setp(pg, k, a, b):
    pg.fill(f'#{k}From', a); pg.dispatch_event(f'#{k}From', 'change'); pg.fill(f'#{k}To', b); pg.dispatch_event(f'#{k}To', 'change')
def txt(pg, box):
    pg.evaluate("document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true)")
    return pg.inner_text(box)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1280, 'height': 900})
    pg.goto(url); pg.click('[data-email^="hannah"]')
    for tab, k, box in [('salesby', 'sales', '#p-salesby'), ('vat', 'vat', '#p-vat'), ('pack', 'pack', '#p-pack')]:
        pg.evaluate(f"location.hash = '#/{tab}'")
        seen = {}
        for a, z in [('2026-12-01', '2026-12-31'), ('2026-10-01', '2026-10-31'), ('2026-01-01', '2026-12-31'), ('2026-03-01', '2026-03-31'), ('2026-12-01', '2026-12-10')]:
            setp(pg, k, a, z); t = txt(pg, box)
            seen[(a, z)] = re.findall(r'£[\d,]+\.\d\d', t)
        check(len({tuple(v) for v in seen.values()}) >= 4, f'{tab}: the figures change with From and To ({len(seen)} periods tried)')
    # a partial month changes the pack figures (the To date is not ignored)
    setp(pg, 'pack', '2026-12-01', '2026-12-10'); t = txt(pg, '#p-pack')
    check('Review and lock work on one whole month' in t, 'pack: a part month can be viewed but not locked')
    # a period that has ended: no live warnings
    setp(pg, 'pack', '2026-10-01', '2026-10-31'); t = txt(pg, '#p-pack')
    check('\u26a0' not in t and 'Set a country' not in t and 'Confirm' not in t, 'pack: a locked past month shows its final result, no live warnings')
    setp(pg, 'pack', '2026-09-01', '2026-09-30'); t = txt(pg, '#p-pack')
    check('Set a country' not in t and 'Not checked again for a period that has ended' in t, 'pack: an unlocked past month also drops live data checks')
    setp(pg, 'pack', '2026-12-01', '2026-12-31'); t = txt(pg, '#p-pack')
    check('Set a country for Birchwell Gifts' in t, 'pack: the current month still shows the live check')
    b.close()
print('\nPROBLEMS:' if problems else '\nALL PERIOD CHECKS PASSED'); [print(' -', x) for x in problems]
sys.exit(1 if problems else 0)
