# Status pills in every list have one width and one left edge, at 1280 and 390, for each role.
import sys, pathlib
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
problems = []
def check(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c: problems.append(m)
TABS = ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'record', 'overdue', 'pack', 'users']
JS = """() => {
  const groups = {};
  const add = (k, e) => { if (!e.offsetParent) return; const r = e.getBoundingClientRect(); (groups[k] = groups[k] || []).push([Math.round(r.width * 10) / 10, Math.round(r.left * 10) / 10, e.textContent.trim()]); };
  document.querySelectorAll('.panel:not([hidden]) .lrow .lst > .pill:first-child').forEach(e => add('rows', e));
  document.querySelectorAll('.panel:not([hidden]) .lrow .lst > .pill:nth-child(n+2)').forEach(e => add('extra', e));
  document.querySelectorAll('.panel:not([hidden]) table.t-stat td .pill, .panel:not([hidden]) table.t-qst td .pill, .panel:not([hidden]) #packBody td .pill, .panel:not([hidden]) #uList td .pill, .panel:not([hidden]) table.t-prod td .pill').forEach(e => add('table:' + e.closest('table').className, e));
  return groups; }"""
with sync_playwright() as p:
    b = p.chromium.launch()
    for who in ('hannah.linden@example.com', 'sam.moss@example.com'):
        for w in (1280, 390):
            pg = b.new_page(viewport={'width': w, 'height': 900})
            pg.goto(url); pg.click(f'[data-email^="{who.split(".")[0]}"]')
            n = 0
            for t in TABS:
                pg.evaluate(f"location.hash = '#/{t}'")
                if pg.is_visible('#p-denied'): continue
                pg.evaluate("document.querySelectorAll('.panel:not([hidden]) details').forEach(d => d.open = true)")
                gaps = pg.evaluate("""() => { const out = []; document.querySelectorAll('.panel:not([hidden]) details.statsec > summary').forEach(s => { const c = s.querySelector('.cnt'); if (!c || !s.offsetParent || !c.offsetParent) return; const tn = [...s.childNodes].find(n => n.nodeType === 3 && n.nodeValue.trim()); if (!tn) return; const r = document.createRange(); r.selectNodeContents(tn); const a = r.getBoundingClientRect(), b = c.getBoundingClientRect(); out.push(Math.round((b.left - a.right) * 10) / 10); }); return out; }""")
                if gaps: check(all(g >= 4 for g in gaps), f'{who.split(".")[0]} {w}px {t}: space between a section name and its count is at least 4px ({sorted(set(gaps))})')
                for k, v in pg.evaluate(JS).items():
                    n += len(v)
                    if k == 'extra':
                        ok = len({x[1] for x in v}) == 1
                    else:
                        ok = len({x[0] for x in v}) == 1 and len({x[1] for x in v}) == 1
                    check(ok, f'{who.split(".")[0]} {w}px {t} {k}: {len(v)} pills, widths and left edges {sorted({(x[0], x[1]) for x in v})[:4]}')
            check(n > 20, f'{who.split(".")[0]} {w}px: pills were found ({n})')
            pg.close()
    b.close()
print('\nPROBLEMS:' if problems else '\nALL PILL CHECKS PASSED'); [print(' -', x) for x in problems]
sys.exit(1 if problems else 0)
