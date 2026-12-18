"""Tile rows on every page and role that has them, at 1280 and 390: the label sits inside the tile under the number,
the summary box comes first with the tiles 24px below it, and on the work lists the tiles sit 32px above the list
and rows are 12px apart. Prints the pages it checked. Run: python3 -I tests/tiles_check.py"""
import pathlib, os, sys
from playwright.sync_api import sync_playwright
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ss_shim.py')).read())
root = pathlib.Path(__file__).resolve().parent.parent
url = (root / 'docs' / 'index.html').as_uri() + '?today=2026-12-14'
problems = []
def check(c, m):
    if not c: print('FAIL ' + m); problems.append(m)
    else: print('PASS ' + m)
OWNER, CLERK, ACCT = 'hannah.linden@example.com', 'sam.moss@example.com', 'r.patel@example.com'
ROLE = {'quotes': 'sales', 'orders': 'sales', 'deliveries': 'sales', 'log': 'sales', 'credits': 'sales', 'product': 'office', 'parties': 'office', 'suppliers': 'office', 'record': 'pay', 'overdue': 'pay', 'pack': 'reports'}
HOST = {'quotes': 'qNeeds', 'orders': 'ordNeeds', 'deliveries': 'delNeeds', 'log': 'lNeeds', 'credits': 'nNeeds', 'product': 'pNeeds', 'parties': 'cNeedsP', 'record': 'rNeeds', 'overdue': 'oNeeds', 'pack': 'kNeeds'}
NAME = {'quotes': 'Quotes', 'orders': 'Orders', 'deliveries': 'Deliveries', 'log': 'Invoices', 'credits': 'Credit notes', 'product': 'Admin > Products and prices', 'parties': 'Admin > Maintain customers', 'suppliers': 'Admin > Maintain suppliers', 'record': 'Payments > Payments received', 'overdue': 'Payments > Credit control', 'pack': 'Reports > Month-end pack'}
WHO = [(OWNER, list(ROLE)), (CLERK, ['quotes', 'orders', 'deliveries', 'log', 'credits', 'product', 'parties', 'suppliers', 'record', 'overdue']), (ACCT, ['pack'])]
LISTS = {'quotes': 'qList', 'orders': 'oList', 'deliveries': 'dList', 'log': 'logBody', 'credits': 'nList'}
JS = """(a) => { const h = document.getElementById(a.host), k = h.querySelector('.kpis'), c = h.querySelector('.card.needs');
  if (!c || !k) return { gap: -1, after: false, inside: false, list: null, rows: null, why: a.host + ' kpis:' + !!k + ' card:' + !!c };
  const kr = k.getBoundingClientRect(), cr = c.getBoundingClientRect();
  const inside = [...k.querySelectorAll('a.kpi')].every(t => { const b = t.querySelector('.kbox').getBoundingClientRect(), l = t.querySelector('.kl').getBoundingClientRect(); return l.top >= b.top && l.bottom <= b.bottom + 0.5; });
  let list = null, rows = null; if (a.list) { const L = document.getElementById(a.list), first = L.querySelector('.listbar'); list = Math.round(first.getBoundingClientRect().top - kr.bottom);
    [...L.querySelectorAll('.statsec')].forEach(s => s.open = true); const r = [...L.querySelectorAll('.wrow')]; rows = []; for (let i = 1; i < r.length; i++) if (r[i].parentNode === r[i - 1].parentNode) { const nx = r[i - 1].nextElementSibling, ref = nx && nx.classList.contains('rowchk') ? nx : r[i - 1]; rows.push(Math.round(r[i].getBoundingClientRect().top - ref.getBoundingClientRect().bottom)); } }
  return { gap: Math.round(kr.top - cr.bottom), after: !!(c.compareDocumentPosition(k) & 4), inside, list, rows }; }"""
done = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for width in (1280, 390):
        ctx = b.new_context(locale='en-GB', viewport={'width': width, 'height': 900}, has_touch=width < 700, is_mobile=width < 700)
        for who, tabs in WHO:
            pg = ctx.new_page(); pg.goto(url); pg.click(f'[data-email="{who}"]')
            for t in [x for x in tabs if x in HOST]:
                pg.click('#r-' + ROLE[t]); pg.click('#t-' + t); pg.wait_for_timeout(60)
                r = pg.evaluate(JS, {'host': HOST[t], 'list': LISTS.get(t)}); label = f'{width} {who.split(".")[0]} {NAME[t]}'
                check(r['gap'] == 24 and r['after'] and r['inside'], f'{label}: summary box, then tiles 24px below, label inside the tile ({r["gap"]}px {r.get("why", "")})')
                if r['list'] is not None:
                    check(r['list'] == 32, f'{label}: 32px from the tiles to the list ({r["list"]}px)')
                    check(all(x == 12 for x in r['rows']), f'{label}: 12px between rows ({set(r["rows"])})')
                done.append(f'{width}: {who.split(".")[0]} on {NAME[t]}')
            pg.close()
        ctx.close()
    b.close()
print('\nPages and roles checked (' + str(len(done)) + '):\n  ' + '\n  '.join(done))
print('\nALL TILE CHECKS PASSED' if not problems else '\nPROBLEMS:\n - ' + '\n - '.join(problems[:30]))
sys.exit(1 if problems else 0)
